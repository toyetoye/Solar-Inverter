"""Heat network of the main unit: from each part's loss to its temperature.

The heatsink is split into three zones along the air path. Air warms as it passes, so the
last zone sees the hottest air. A quarter of the air goes over the magnetic parts instead.
All coefficients are engineering estimates for the heatsink and fans in the parts list.
"""
import numpy as np
import losses as L

CP_AIR = 1005.0
RHO0 = 1.10                 # air density at 45 C, sea level (kg/m3)

LIMITS = dict(tj=125.0, sink=90.0, tx=115.0, ind=120.0, cap=85.0, cap_lv=90.0, air=65.0)
LIMIT_NAMES = dict(tj="transistor junction", sink="heatsink", tx="transformer", ind="filter inductor",
                   cap="rail capacitor", cap_lv="battery-side capacitor", air="air inside the unit")


class Unit:
    def __init__(self, flow=1.0, density=1.0, fans=True, r25_hv=L.R25_HV, fw_parallel=1, pad=0.5, n_ok=3):
        self.flow = flow              # share of the clean-filter airflow (a clogged filter or one fan lowers it)
        self.density = density        # air density against sea level (0.87 at 1,200 m)
        self.fans = fans
        self.r25_hv = r25_hv
        self.fw_parallel = fw_parallel
        self.pad = pad                # insulating pad plus interface, K/W per TO-247
        self.n_ok = n_ok
        self.spread = False           # True: share power over all battery stages (used when hot)
        self.loss_scale = 1.0         # for the pessimistic check: every loss multiplied by this
        self.fan_speed = 1.0          # 1 = full speed; the firmware slows the fans when the unit is cool
        self.c_encl = 12000.0         # J/K: enclosure, boards and the air inside, for the no-fan case
        self.t_air_nat = None
        # heatsink: 300 mm wide, 400 mm along the air path, 60 mm fins; about 6 kg
        self.frac = np.array([0.30, 0.35, 0.35])       # zone lengths: rail-side + solar, battery-side, output bridge
        self.c_zone = 5400.0 * self.frac               # J/K
        self.g_cond = 15.0                             # W/K between neighbouring zones along the base and fins
        self.ha_full = 52.0                            # W/K fin surface conductance at clean-filter airflow
        self.vdot = 0.055                              # m3/s through the unit with a clean filter, both fans
        self.sink_share = 0.75
        self.ha_nat = 6.0                              # W/K whole heatsink with no fans
        self.g_encl_nat = 12.0                         # W/K enclosure to room with no fans
        # magnetic parts and capacitors (K/W to local air: forced at clean flow, natural)
        self.r_tx = (2.0, 5.0); self.c_tx = 565.0
        self.r_ind = (1.2, 3.0); self.c_ind = 900.0
        self.r_cap = 8.0                               # rail capacitor core to air
        self.r_cap_lv = 20.0                           # 470 uF battery-side capacitor core to air
        self.rjc = dict(lv=0.29, hv=0.55, igbt=0.35, fw=0.45, boost=0.50)

    # ---- air ----
    def mcp(self):
        return self.vdot * self.flow * RHO0 * self.density * CP_AIR

    def zone_conductance(self):
        """Effective conductance of each zone to the air arriving at it."""
        m = self.mcp() * self.sink_share
        ha = self.ha_full * self.frac * (self.flow ** 0.8) * (self.density ** 0.8)
        return m, m * (1 - np.exp(-ha / m))

    def r_part(self, pair):
        if not self.fans:
            return pair[1]
        return min(pair[1], pair[0] / ((self.flow * self.density) ** 0.6))

    # ---- losses at an operating point ----
    def losses(self, op, T):
        """op: vb, p_bat (W at the rail from the battery stages, + discharge), i_bridge, i_out, i_grid, v_ac,
        pv (list of (watts, volts) per string). T: current temperatures. Returns heat by node."""
        vb = op["vb"]; vr = L.rail_target(vb)
        st = L.battery_stages(vb, op["p_bat"], dict(lv=T["tj_lv"], hv=T["tj_hv"], tx=T["tx"]), self.r25_hv, self.n_ok, self.spread)
        n = st["n_run"]
        br = L.bridge_losses(op["i_bridge"], op.get("v_ac", 230.0), vr, T["tj_igbt"], self.fw_parallel)
        ac = L.ac_path_losses(op["i_bridge"], op["i_out"], op["i_grid"], T["ind"], op.get("running", True))
        bo = [L.boost_losses(p, v, vr, T["zone"][0] + 15) for p, v in op.get("pv", [])]
        p_boost = sum(b["sw"] for b in bo)
        i_bat = op["p_bat"] / vb
        p_cap = L.rail_cap_losses(abs(op["i_bridge"]) * op.get("v_ac", 230.0), vr)
        q = dict(
            zone=np.array([n * st["hv"] + p_boost, n * st["lv"], br["bridge"] + br["fw"]]),
            tx=st["tx"], n_run=n, stage_duty=st["duty"],
            ind=ac["ind"] / 2.0,
            mag_air=n * (st["tx"] + st["ind"]) + ac["ind"] + sum(b["ind"] for b in bo),
            other=n * (st["cap_el"] + st["misc"]) + ac["wiring"] + ac["damp"] + L.R_MAIN_PATH * i_bat ** 2
                  + 16 * p_cap + L.P_STANDBY + (max(1.5, L.P_FAN * self.fan_speed ** 3) if self.fans else 0.0),
            dev=dict(lv=st["lv"] / 8.0 / max(st["duty"], 1e-6) if n else 0.0,
                     hv=st["hv"] / 4.0 / max(st["duty"], 1e-6) if n else 0.0,
                     igbt=br["bridge"] / 8.0, fw=br["fw"] / (2.0 * self.fw_parallel),
                     boost=max([b["sw"] for b in bo], default=0.0) / 2.0),
            cap=p_cap, cap_lv=0.2 * st["i_el"] ** 2 * st["duty"])
        if self.loss_scale != 1.0:
            k = self.loss_scale
            q["zone"] = q["zone"] * k
            for name in ("tx", "ind", "mag_air", "other", "cap", "cap_lv"):
                q[name] *= k
            q["dev"] = {a: b * k for a, b in q["dev"].items()}
        q["total"] = float(q["zone"].sum() + q["mag_air"] + q["other"])
        return q

    # ---- temperatures ----
    def blank(self, t_in):
        return dict(zone=np.full(3, t_in + 5.0), tx=t_in + 10.0, ind=t_in + 10.0, tj_lv=t_in + 10, tj_hv=t_in + 10,
                    tj_igbt=t_in + 10, tj_fw=t_in + 10, tj_boost=t_in + 10, cap=t_in + 5, cap_lv=t_in + 5,
                    air=t_in + 3, t_in=t_in)

    def zone_flux(self, zone, t_in, q):
        """Net heat into each zone (W) for the present zone temperatures."""
        out = np.array(q, dtype=float)
        if self.fans:
            m, g = self.zone_conductance()
            ta = t_in
            for k in range(3):
                qc = g[k] * (zone[k] - ta)
                out[k] -= qc
                ta += qc / m
        else:
            out -= self.ha_nat * self.frac * (zone - (self.t_air_nat if self.t_air_nat is not None else t_in))
        out[0] -= self.g_cond * (zone[0] - zone[1])
        out[1] -= self.g_cond * (2 * zone[1] - zone[0] - zone[2])
        out[2] -= self.g_cond * (zone[2] - zone[1])
        return out

    def local_air(self, t_in, q, dt=None):
        """Air temperature around the magnetic parts and around the capacitors and control boards."""
        if self.fans:
            m = self.mcp()
            self.t_air_nat = None
            t_cap = t_in + q["other"] * 0.3 / m
            return t_cap + 0.5 * q["mag_air"] / (m * (1 - self.sink_share)), t_cap
        settled = t_in + q["total"] / self.g_encl_nat
        if dt is None:
            self.t_air_nat = settled
        else:
            if self.t_air_nat is None:
                self.t_air_nat = t_in + 5.0
            self.t_air_nat += dt * self.g_encl_nat * (settled - self.t_air_nat) / self.c_encl
        return self.t_air_nat, self.t_air_nat

    def junctions(self, T, q):
        z = T["zone"]; d = q["dev"]
        T["tj_hv"] = z[0] + d["hv"] * (self.rjc["hv"] + self.pad)
        T["tj_boost"] = z[0] + d["boost"] * (self.rjc["boost"] + self.pad)
        T["tj_lv"] = z[1] + d["lv"] * (self.rjc["lv"] + self.pad)
        T["tj_igbt"] = z[2] + d["igbt"] * (self.rjc["igbt"] + self.pad)
        T["tj_fw"] = z[2] + d["fw"] * (self.rjc["fw"] + self.pad)

    def step(self, T, op, t_in, dt):
        """Advance the temperatures by dt seconds. dt should be 5 s or less."""
        q = self.losses(op, T)
        t_mag, t_cap = self.local_air(t_in, q, dt)
        T["zone"] = T["zone"] + dt * self.zone_flux(T["zone"], t_in, q["zone"]) / self.c_zone
        T["tx"] += dt * (q["tx"] - (T["tx"] - t_mag) / self.r_part(self.r_tx)) / self.c_tx
        T["ind"] += dt * (q["ind"] - (T["ind"] - t_mag) / self.r_part(self.r_ind)) / self.c_ind
        self.junctions(T, q)
        T["cap"] = t_cap + q["cap"] * self.r_cap
        T["cap_lv"] = t_cap + q["cap_lv"] * self.r_cap_lv
        T["air"] = t_cap; T["t_in"] = t_in
        return q

    def steady(self, op, t_in):
        """Settled temperatures at a fixed operating point. Returns (temperatures, heat)."""
        T = self.blank(t_in)
        q = None
        for _ in range(60):
            q = self.losses(op, T)
            t_mag, t_cap = self.local_air(t_in, q)
            # zone temperatures: three linear equations, solved by building the matrix from unit steps
            f0 = self.zone_flux(np.zeros(3), t_in, q["zone"])
            A = np.zeros((3, 3))
            for k in range(3):
                e = np.zeros(3); e[k] = 1.0
                A[:, k] = self.zone_flux(e, t_in, q["zone"]) - f0
            zone = np.linalg.solve(A, -f0)
            T["zone"] = 0.5 * T["zone"] + 0.5 * zone
            T["tx"] = 0.5 * T["tx"] + 0.5 * (t_mag + q["tx"] * self.r_part(self.r_tx))
            T["ind"] = 0.5 * T["ind"] + 0.5 * (t_mag + q["ind"] * self.r_part(self.r_ind))
            self.junctions(T, q)
            T["cap"] = t_cap + q["cap"] * self.r_cap
            T["cap_lv"] = t_cap + q["cap_lv"] * self.r_cap_lv
            T["air"] = t_cap
            if max(T["tj_lv"], T["tj_hv"], T["tx"]) > 400:
                break                                   # thermal runaway: far beyond any limit
        T["t_in"] = t_in
        return T, q

    @staticmethod
    def margins(T):
        """Margin to each limit in kelvin (negative = over the limit)."""
        return dict(tj=LIMITS["tj"] - max(T["tj_lv"], T["tj_hv"], T["tj_igbt"], T["tj_fw"], T["tj_boost"]),
                    sink=LIMITS["sink"] - float(np.max(T["zone"])), tx=LIMITS["tx"] - (T["tx"] + 10.0),
                    ind=LIMITS["ind"] - (T["ind"] + 10.0), cap=LIMITS["cap"] - T["cap"],
                    cap_lv=LIMITS["cap_lv"] - T["cap_lv"], air=LIMITS["air"] - T["air"])


def island_op(p_out, vb, pf=1.0, pv=()):
    """Operating point when the inverter alone carries p_out watts of load from the battery (and any solar)."""
    i = p_out / pf / 230.0
    p_pv = sum(p for p, v in pv)
    return dict(vb=vb, p_bat=(p_out * 1.022 + 90.0) - p_pv * 0.985, i_bridge=i, i_out=i, i_grid=0.0, pv=list(pv))


def charge_op(p_chg, vb, p_pass=0.0):
    """Grid present: p_chg watts into the battery stages from the grid, p_pass watts passed through to loads."""
    i_b = p_chg / 0.975 / 230.0
    return dict(vb=vb, p_bat=-p_chg, i_bridge=i_b, i_out=p_pass / 230.0, i_grid=i_b + p_pass / 230.0, pv=[],
                running=p_chg > 1.0)


def max_power(unit, t_in, vb, pf=1.0):
    """Largest continuous load from the battery that keeps every limit, and which limit binds.

    Tried with the power shared over all stages and with as few stages as possible; the better one counts.
    """
    best = (-1.0, "none", {})
    for spread in (True, False):
        unit.spread = spread
        lo, hi = 0.0, 12400.0
        T, _ = unit.steady(island_op(hi, vb, pf), t_in)
        m = unit.margins(T)
        if min(m.values()) >= 0:
            unit.spread = False
            return hi, "none", m
        for _ in range(18):
            mid = 0.5 * (lo + hi)
            T, _ = unit.steady(island_op(mid, vb, pf), t_in)
            if min(unit.margins(T).values()) >= 0:
                lo = mid
            else:
                hi = mid
        T, _ = unit.steady(island_op(hi, vb, pf), t_in)
        m = unit.margins(T)
        if lo > best[0]:
            best = (lo, min(m, key=m.get), m)
    unit.spread = False
    return best


# ---------------- short events: junction temperature inside one mains cycle ----------------
FOSTER = dict(   # (K/W, s) pairs junction to case
    igbt=[(0.04, 1e-4), (0.09, 1e-3), (0.13, 1e-2), (0.09, 8e-2)],
    diode=[(0.07, 1e-4), (0.15, 1e-3), (0.22, 1e-2), (0.16, 8e-2)],
    lv=[(0.03, 1e-4), (0.07, 1e-3), (0.11, 1e-2), (0.08, 8e-2)],
)
C_CASE = 2.5        # J/K, TO-247 copper tab and mould


def overload_event(i_rms_demand, v_out, seconds, t_sink=88.0, v_rail=440.0, i_clip=88.0, fw_parallel=1, pad=0.5):
    """Hottest junction in the output bridge during a short overload, 50 Hz resolved.

    The bridge limits its current at i_clip (peak). Returns the peak junction temperature of the
    freewheel transistor, the freewheel diode and a bridge transistor.
    """
    dt = 1e-4
    n = int(seconds / dt)
    t = np.arange(n) * dt
    s = np.sin(2 * np.pi * 50 * t)
    i = np.clip(np.sqrt(2) * i_rms_demand * s, -i_clip, i_clip)
    d = np.minimum(1.0, np.sqrt(2) * v_out * np.abs(s) / v_rail)
    ia = np.abs(i)
    tj_guess = 130.0
    p_fw_i = np.where(i > 0, (1 - d) * ia * L.igbt_v(ia / fw_parallel, tj_guess), 0.0) / fw_parallel
    p_fw_d = np.where(i < 0, (1 - d) * ia * L.diode_v(ia / fw_parallel, tj_guess), 0.0) / fw_parallel
    ets = 2.8e-3
    p_br = np.where(i > 0, d * (ia / 2) * L.igbt_v(ia / 2, tj_guess)
                    + L.F_BR * ets * (ia / 2 / 75.0) * (v_rail / 2 / 400.0), 0.0)

    def run(p_chips, kinds):
        tc = t_sink + sum(float(p.mean()) for p in p_chips) * 0.0     # case starts at the heatsink temperature
        st = [np.zeros(4) for _ in p_chips]
        peak = [0.0] * len(p_chips)
        for k in range(n):
            ptot = 0.0
            for c, (p, kind) in enumerate(zip(p_chips, kinds)):
                rise = 0.0
                for j, (r, tau) in enumerate(FOSTER[kind]):
                    st[c][j] += dt * (p[k] * r - st[c][j]) / tau
                    rise += st[c][j]
                peak[c] = max(peak[c], tc + rise)
                ptot += p[k]
            tc += dt * (ptot - (tc - t_sink) / pad) / C_CASE
        return peak

    fw = run([p_fw_i, p_fw_d], ["igbt", "diode"])
    br = run([p_br], ["igbt"])
    return dict(fw_igbt=fw[0], fw_diode=fw[1], bridge=br[0])
