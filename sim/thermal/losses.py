"""Loss model of the main unit: where the heat comes from at any operating point.

Every figure here is an estimate from typical datasheet values for the class of part in the
parts list. None is measured. The values that matter most are collected at the top so they
can be replaced when real parts are chosen.
"""
import numpy as np

# ---- battery stage (one of three) ----
N_TR = 4.2            # turns ratio, rail side : battery side
L_S = 3.0e-6          # series inductance seen from the battery side (H)
F_DAB = 50e3          # switching frequency (Hz)
R25_LV = 8.8e-3       # battery-side MOSFET on-resistance at 25 C, each (ohm). 200 V 8 mOhm typical, plus 10%
R25_HV = 80e-3        # rail-side MOSFET on-resistance at 25 C (ohm). The parts list says "80 mOhm or lower"
# The wound parts are designed in hardware/magnetics; these figures come from results.md there.
R_TX_PRI = 2.1e-3     # transformer battery winding at 50 kHz, harmonics included, at 100 C (ohm)
R_TX_SEC = 21.6e-3    # transformer rail winding, the same (ohm)
R_IND = 12.3e-3       # series inductor wire at 100 C (ohm)
R_PRI_REST = 2.9e-3   # battery-side blocking capacitors, bars and leads (ohm). Estimate
R_SEC_REST = 15e-3    # rail-side blocking capacitors, board copper and leads (ohm). Estimate
TX_AE = 5.35e-4       # transformer core cross-section (m2): E 65/32/27
TX_VE = 7.865e-5      # transformer core volume (m3)
TX_N1 = 5             # battery-side turns (5 : 21 gives the 4.2 ratio)
IND_CORE = 9.2        # series inductor core (W) at IND_REF amps peak on the battery side
IND_REF = 89.0
IND_EXP = 1.91        # how the core heat rises with peak current
IND_FRINGE = 1.9      # heat in the inductor wire from the field at its gap (W), while the stage runs
C_LEG_LV = 10e-9      # capacitance one battery-side leg must swing (F): devices plus the 3 nF added parts
C_LEG_HV = 1.0e-9     # the same for a rail-side leg: devices plus the 400 pF added parts
R_STAGE_PATH = 1.5e-3 # stage fuse, sensor and copper (ohm)
R_MAIN_PATH = 1.0e-3  # main fuse, contactor, shunt and bars (ohm)

# ---- output bridge ----
F_BR = 20e3           # switching frequency (Hz); assumed, the design summary does not fix it
I_NOM_IGBT = 75.0
R_FILT = 7.3e-3       # each filter inductor winding at 100 C (ohm), from hardware/magnetics
P_FILT_CORE = 14.7    # each filter inductor (W) from the switching ripple: core, core faces at the gaps
                      # and the wire near the gaps. Roughly constant while the bridge runs
R_BUS = 4e-3          # bridge to output terminals: relay, fuse, sensor, copper (ohm)
R_GRID = 8e-3         # grid terminals to AC bus: four relay contacts, fuse, filter choke (ohm)
P_DAMP = 7.0          # damping resistor across the filter capacitor (W at 230 V)

# ---- solar stage (one of two) ----
F_BOOST = 20e3
L_BOOST = 0.8e-3      # boost inductor (H)
R_BOOST_L = 26.1e-3   # its wire at 100 C (ohm), from hardware/magnetics
P_BOOST_RIP = 14.0    # its heat from the ripple (W) at 5.5 A peak to peak: core, gap faces, wire near the gaps
BOOST_RIP_EXP = 1.57  # how that heat rises with the ripple

# ---- always-on ----
P_STANDBY = 35.0      # supplies, controllers, display link, relay coils, rail balancing resistors
P_FAN = 14.0          # both fans at full speed


def r_mos(r25, tj):
    """MOSFET on-resistance against junction temperature (about 2.2 times at 150 C)."""
    return r25 * ((tj + 273.15) / 298.15) ** 2.3


def rail_target(vb):
    return min(470.0, max(420.0, N_TR * vb))


def dab_wave(vb, vr, p):
    """Ideal phase-shift waveform of one battery stage. Currents are on the battery side.

    Returns RMS current, peak current, current each bridge switches off, and whether each bridge
    switches softly. Dead time and magnetising current are ignored; the circuit simulation in
    sim/battery-stage is the check on this.
    """
    n = 720
    th = (np.arange(n) + 0.5) * 2 * np.pi / n
    v1 = np.where(th < np.pi, vb, -vb)
    v2 = vr / N_TR

    def wave(phi):
        s = np.where(((th - phi) % (2 * np.pi)) < np.pi, v2, -v2)
        i = np.cumsum((v1 - s) / (2 * np.pi * F_DAB * L_S) * (2 * np.pi / n))
        return s, i - i.mean()

    sign = 1.0 if p >= 0 else -1.0
    lo, hi = 0.0, np.pi / 2
    for _ in range(30):
        mid = 0.5 * (lo + hi)
        s, i = wave(sign * mid)
        if sign * (v1 * i).mean() < abs(p):
            lo = mid
        else:
            hi = mid
    phi = sign * hi
    s, i = wave(phi)
    i_lv = i[0]                                   # current as the battery bridge output rises
    k = int(round((phi % (2 * np.pi)) / (2 * np.pi) * n)) % n
    i_hv = i[k]                                   # current as the rail bridge output rises
    return dict(phi=np.degrees(phi), i_rms=float(np.sqrt((i * i).mean())), i_pk=float(np.abs(i).max()),
                i_off_lv=float(abs(i_lv)), i_off_hv=float(abs(i_hv)),
                zvs_lv=bool(i_lv < -8.0), zvs_hv=bool(i_hv > 3.0 * N_TR))


class DabTable:
    """Waveform results on a grid, so a long run does not solve the waveform every step."""
    def __init__(self):
        self.vb = np.arange(78.0, 120.1, 2.0)
        self.p = np.arange(-5400.0, 5400.1, 200.0)
        keys = ("i_rms", "i_pk", "i_off_lv", "i_off_hv", "zvs_lv", "zvs_hv")
        self.t = {k: np.zeros((len(self.vb), len(self.p))) for k in keys}
        for a, vb in enumerate(self.vb):
            for b, p in enumerate(self.p):
                w = dab_wave(vb, rail_target(vb), p)
                for k in keys:
                    self.t[k][a, b] = w[k]

    def get(self, vb, p):
        vb = min(max(vb, self.vb[0]), self.vb[-1]); p = min(max(p, self.p[0]), self.p[-1])
        a = min(int((vb - self.vb[0]) / 2.0), len(self.vb) - 2); fa = (vb - self.vb[a]) / 2.0
        b = min(int((p - self.p[0]) / 200.0), len(self.p) - 2); fb = (p - self.p[b]) / 200.0
        out = {}
        for k, t in self.t.items():
            out[k] = ((1 - fa) * (1 - fb) * t[a, b] + fa * (1 - fb) * t[a + 1, b]
                      + (1 - fa) * fb * t[a, b + 1] + fa * fb * t[a + 1, b + 1])
        return out


_TABLE = None


def table():
    global _TABLE
    if _TABLE is None:
        _TABLE = DabTable()
    return _TABLE


def stage_losses(vb, p, t_lv=100.0, t_hv=100.0, t_tx=100.0, r25_hv=R25_HV):
    """Heat in one battery stage delivering p watts (negative = charging), by where it appears."""
    if abs(p) < 1.0:
        return dict(lv=0.0, hv=0.0, tx=0.0, ind=0.0, cap_el=0.0, misc=0.0, i_rms=0.0, i_el=0.0)
    w = table().get(vb, p)
    vr = rail_target(vb)
    i = w["i_rms"]; i_r = i / N_TR
    lv = 2 * (r_mos(R25_LV, t_lv) / 2) * i * i                              # eight devices, two per position
    lv += 4 * F_DAB * (0.25 * vb * w["i_off_lv"] * 25e-9 + 1.0 * w["i_off_lv"] * 150e-9)
    lv += (1 - w["zvs_lv"]) * 4 * F_DAB * C_LEG_LV * vb * vb                # hard switching
    hv = 2 * r_mos(r25_hv, t_hv) * i_r * i_r                                # four devices
    io = w["i_off_hv"] / N_TR
    hv += 4 * F_DAB * (10e-6 + 0.25 * vr * io * 10e-9 + 1.0 * io * 200e-9)
    hv += (1 - w["zvs_hv"]) * 4 * F_DAB * C_LEG_HV * vr * vr
    kcu = 1 + 0.0039 * (t_tx - 100.0)
    cu_tx = (R_TX_PRI * i * i + R_TX_SEC * i_r * i_r) * kcu
    cu_ind = R_IND * i_r * i_r * kcu
    cu_rest = R_PRI_REST * i * i + R_SEC_REST * i_r * i_r
    b_pk = vb / (4 * TX_N1 * F_DAB * TX_AE)
    core = TX_VE * 142e3 * (b_pk / 0.2) ** 2.6                              # ferrite at 50 kHz, 100 C
    i_el = 0.033 * i; i_film = 0.19 * i                                     # shares found in sim/battery-stage
    cap_el = 4 * 0.2 * i_el * i_el
    misc = 2 * 0.004 * i_film * i_film + R_STAGE_PATH * (p / vb) ** 2 + cu_rest
    ind = cu_ind + IND_CORE * (w["i_pk"] / IND_REF) ** IND_EXP + IND_FRINGE
    return dict(lv=lv, hv=hv, tx=cu_tx + core, ind=ind,
                cap_el=cap_el, misc=misc, i_rms=i, i_el=i_el)


def battery_stages(vb, p_total, temps, r25_hv=R25_HV, n_ok=3, spread=False):
    """Share p_total (W at the rail, negative = charging) between the stages.

    Runs as few stages as will carry the power, and below 800 W runs one stage in bursts,
    as the design summary requires. spread=True shares the power over every stage instead,
    which is cooler for the transformers when the unit is hot.
    """
    p_abs = abs(p_total)
    if p_abs < 1.0:
        z = stage_losses(vb, 0.0)
        z.update(n_run=0, duty=0.0)
        return z
    n_run = n_ok if spread else min(n_ok, max(1, int(np.ceil(p_abs / 3600.0))))
    p_each = p_total / n_run
    duty = 1.0
    if n_run == 1 and p_abs < 800.0:
        duty = p_abs / 800.0
        p_each = np.sign(p_total) * 800.0
    s = stage_losses(vb, p_each, temps.get("lv", 100.0), temps.get("hv", 100.0), temps.get("tx", 100.0), r25_hv)
    out = {k: v * duty for k, v in s.items()}
    out.update(n_run=n_run, duty=duty, i_rms=s["i_rms"], i_el=s["i_el"])
    return out


def igbt_v(i, tj):
    return (0.95 - 0.0012 * (tj - 25)) + (0.009 + 4e-5 * (tj - 25)) * i


def diode_v(i, tj):
    return (1.05 - 0.0016 * (tj - 25)) + (0.008 + 0.8e-5 * (tj - 25)) * i


_TH = (np.arange(200) + 0.5) * np.pi / 200


def bridge_losses(i_rms, v_ac, v_rail, tj=110.0, fw_parallel=1):
    """Heat in the output bridge at a bridge current i_rms (either direction).

    Splits into the eight bridge transistors (two per position) and the freewheel pair.
    """
    if i_rms < 0.05:
        return dict(bridge=0.0, fw=0.0)
    i = np.sqrt(2) * i_rms * np.sin(_TH)
    d = np.minimum(1.0, np.sqrt(2) * v_ac * np.sin(_TH) / v_rail)
    cond_b = float((d * i * 2 * igbt_v(i / 2, tj)).mean())
    cond_f = float(((1 - d) * i * (igbt_v(i / fw_parallel, tj) + diode_v(i / fw_parallel, tj))).mean())
    ets = 2.0e-3 + 1.0e-3 * (tj - 25) / 125.0
    sw = F_BR * ets * (float(i.mean()) / I_NOM_IGBT) * (v_rail / 400.0)
    return dict(bridge=cond_b + 0.85 * sw, fw=cond_f + 0.15 * sw)


def ac_path_losses(i_bridge, i_out, i_grid, t_ind=100.0, running=True):
    k = 1 + 0.0039 * (t_ind - 100.0)
    ind = 2 * (R_FILT * k * i_bridge ** 2) + (2 * P_FILT_CORE if running else 0.0)
    wiring = R_BUS * i_out ** 2 + R_GRID * i_grid ** 2
    return dict(ind=ind, wiring=wiring, damp=P_DAMP if (running or i_grid > 0) else 0.0)


def boost_losses(p_pv, v_pv, v_rail, tj=100.0):
    """Heat in one solar stage."""
    if p_pv < 1.0:
        return dict(sw=0.0, ind=0.0)
    i = p_pv / v_pv
    if v_pv >= v_rail:
        return dict(sw=0.9 * i, ind=R_BOOST_L * i * i)
    d = 1 - v_pv / v_rail
    ripple = v_pv * d / (L_BOOST * F_BOOST)                                  # A peak to peak
    sw = d * i * (0.9 + 0.02 * i) + F_BOOST * 1.2e-3 * (i / 50.0) * (v_rail / 400.0) * (1 + 0.3 * (tj - 25) / 125)
    sw += (1 - d) * i * (0.9 + 0.03 * i)
    return dict(sw=sw, ind=R_BOOST_L * i * i + P_BOOST_RIP * (ripple / 5.5) ** BOOST_RIP_EXP)


def rail_cap_losses(p_ac, v_rail, esr=0.10):
    """100 Hz ripple heating in each of the sixteen rail capacitors (W each)."""
    i_100 = p_ac / (np.sqrt(2) * v_rail) / 8.0
    return esr * i_100 * i_100


if __name__ == "__main__":
    print("Check against the circuit simulation (4.3 kW, hot rail-side switches):")
    for vb in (80, 90, 100, 110, 117):
        w = dab_wave(vb, rail_target(vb), 4300 + 80)
        s = stage_losses(vb, 4300)
        print(vb, {k: round(float(v), 1) for k, v in w.items()}, {k: round(float(v), 1) for k, v in s.items()})
    for i in (13, 26, 52.2, 62):
        print(i, bridge_losses(i, 230, 450))
