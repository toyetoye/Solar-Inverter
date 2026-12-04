"""Averaged time-domain model of the whole inverter (Revision B).

Switching is averaged out: each power stage is a controlled source with its limits,
delays and losses. The AC side is simulated as a waveform (25 us step), so grid cuts,
relay timing, current limiting and distortion are visible. See README.md for what the
model leaves out.

Sign conventions: bridge current i_L flows from the bridge into the AC bus; grid current
i_g flows from the grid into the AC bus; battery-stage power p_dab is positive when the
battery feeds the rail; battery current is positive on discharge.
"""
import math, random
from math import sin, cos, pi, sqrt, hypot, exp, copysign
import numpy as np

TWO_PI = 2 * pi
SQ2 = sqrt(2.0)

OCV_SOC = [0, .02, .05, .1, .2, .3, .5, .7, .9, .95, .98, 1.0]
OCV_V = [2.80, 3.00, 3.15, 3.20, 3.25, 3.27, 3.29, 3.31, 3.33, 3.36, 3.42, 3.55]


class Params:
    dt = 25e-6
    # rail
    C_rail = 4.8e-3
    N = 4.2; rail_min = 420.0; rail_max = 470.0
    rail_trip = 520.0; rail_boost_off = 500.0; rail_stop = 340.0
    p_aux = 40.0
    # battery
    n_cells = 32; cap_ah = 280.0; r_bat = 0.020
    i_bat_trip = 250.0; v_bat_trip = 125.0; C_bb = 5.9e-3
    i_dis_max = 165.0; i_chg_max = 140.0; v_cv = 116.0
    # battery stages
    n_stage = 3; p_stage = 4300.0; tau_dab = 0.3e-3
    p_stage_peak = 5200.0; i_dis_peak = 200.0; t_peak = 1.0     # short-term rating of the battery stages
    # rail loop
    rail_kp = 200.0; rail_ki = 4800.0; rail_fast_band = 20.0; rail_kfast = 1500.0
    # output bridge and filter
    L = 0.7e-3; R_L = 0.03; C_f = 10e-6; m_max = 0.97
    C_d = 20e-6; R_d = 3.3     # damping branch across the filter capacitor (0 = not fitted)
    i_lim = 88.0; i_hw = 95.0
    ki_cur = 0.4; kv = 0.06; kr = 30.0; kr_h = 5.0
    v_clamp = 0.0          # varistor across the filter capacitor: starts to conduct at this voltage (0 = not fitted)
    # relays (seconds) and their spread
    t_close = 12e-3; t_open = 6e-3; t_jit = 2e-3
    # grid window
    v_lo = 170.0; v_hi = 265.0; f_lo = 45.0; f_hi = 55.0
    t_qual = 0.4; flicker_n = 3; flicker_window = 10.0
    i_grid_lim = 63.0; p_chg_set = 10000.0; assist = False
    # outputs: rated current (A rms) and battery level below which each is shed
    out_rating = (10.9, 15.2, 26.1); shed_soc = (0.10, 0.30, 0.0)
    # solar
    pv_modules = 9; pv_voc = 49.9; pv_isc = 13.9; pv_vmp = 41.9; pv_imp = 13.13

    def __init__(self, **kw):
        for k, v in kw.items():
            if not hasattr(Params, k): raise KeyError(k)
            setattr(self, k, v)


# ---------------------------------------------------------------- loads
class LoadR:
    """Resistive load given in watts at 230 V."""
    def __init__(s, watts): s.G = watts / 52900.0; s.on = True
    def pre(s, v, dt): return s.G, 0.0
    def post(s, v, dt): pass
    def idle(s, dt): pass


class LoadRL:
    """Linear load given as apparent power (VA) and power factor."""
    def __init__(s, va, pf):
        z = 52900.0 / va; s.R = z * pf; s.Lx = z * sqrt(1 - pf * pf) / (TWO_PI * 50); s.i = 0.0; s.on = True
    def pre(s, v, dt):
        s.i = (s.i + dt / s.Lx * v) / (1 + dt * s.R / s.Lx); return 0.0, s.i
    def post(s, v, dt): pass
    def idle(s, dt): s.i = 0.0


class LoadMotor:
    """Direct-on-line motor (fixed-speed air conditioner). Draws lra times running current until it is up to speed."""
    def __init__(s, run_w, pf_run=0.85, lra=5.5, pf_start=0.45, t_start=0.35):
        s.i_run = run_w / (230 * pf_run); s.pf_r = pf_run; s.pf_s = pf_start; s.lra = lra; s.t_start = t_start
        s.prog = 0.0; s.i = 0.0; s.vsq = 0.0; s.on = True
    def pre(s, v, dt):
        s.vsq += dt / 0.01 * (v * v - s.vsq)
        s.prog = min(1.0, s.prog + dt / s.t_start * (s.vsq / 52900.0))
        k = s.prog ** 3
        mult = s.lra + (1 - s.lra) * k; pf = s.pf_s + (s.pf_r - s.pf_s) * k
        z = 230.0 / (s.i_run * mult); R = z * pf; Lx = z * sqrt(1 - pf * pf) / (TWO_PI * 50)
        s.i = (s.i + dt / Lx * v) / (1 + dt * R / Lx); return 0.0, s.i
    def post(s, v, dt): pass
    def idle(s, dt): s.i = 0.0; s.prog = max(0.0, s.prog - dt / 1.5); s.vsq = 0.0


class LoadRect:
    """Rectifier with a storage capacitor and a constant-power load (electronics without power-factor correction)."""
    def __init__(s, watts):
        s.P = watts; s.C = watts * 2e-6; s.Rs = 600.0 / watts; s.Ls = 0.3 / watts; s.vr = 300.0; s.i = 0.0; s.on = True
    def pre(s, v, dt):
        s.i = max(0.0, (s.i + dt / s.Ls * (abs(v) - s.vr - 1.5)) / (1 + dt * s.Rs / s.Ls))
        return 0.0, copysign(s.i, v)
    def post(s, v, dt):
        pl = s.P if s.vr > 150 else s.P * (s.vr / 150) ** 2
        s.vr += dt * (s.i - pl / max(s.vr, 20.0)) / s.C
    def idle(s, dt): s.i = 0.0; s.post(0.0, dt)


# ---------------------------------------------------------------- grid
class Grid:
    """Grid or generator seen from the grid terminals.

    state: 'ok', 'open' (supply opened upstream; r_nb is what the neighbours still hang on the line),
    'short' (line pulled to zero), 'off' (nothing connected).
    """
    def __init__(s, v=230.0, f=50.0, R=0.4, L=0.3e-3, r_nb=1e6, droop_hz=0.0, droop_v=0.0, p_rated=5000.0):
        s.v = v; s.f = f; s.R = R; s.L = L; s.r_nb = r_nb; s.state = 'ok'; s.sag = 1.0
        s.phi = 0.0; s.droop_hz = droop_hz; s.droop_v = droop_v; s.p_rated = p_rated; s.p_f = 0.0
        s.vfun = None; s.ffun = None; s.src = 0.0
    def update(s, t, dt, i_g):
        v = s.vfun(t) if s.vfun else s.v
        f = s.ffun(t) if s.ffun else s.f
        if s.droop_hz or s.droop_v:
            s.p_f += dt / 0.25 * (s.src * i_g - s.p_f)
            x = s.p_f / s.p_rated
            f -= s.droop_hz * x; v *= (1 - s.droop_v * x)
        s.phi = (s.phi + TWO_PI * f * dt) % TWO_PI
        s.src = SQ2 * v * s.sag * sin(s.phi) if s.state == 'ok' else 0.0
        return s.src


# ---------------------------------------------------------------- phase-locked loop
class PLL:
    def __init__(s, dt, bw=25.0):
        s.dt = dt; s.w0 = TWO_PI * 50; s.w = s.w0; s.v1 = 0.0; s.qv = 0.0; s.th = 0.0
        wn = TWO_PI * bw; s.kp = 1.414 * wn; s.ki = wn * wn; s.integ = 0.0; s.A = 0.0; s.f = 50.0
    def update(s, v):
        dt = s.dt; w = s.w
        s.v1 += dt * w * (1.414 * (v - s.v1) - s.qv)
        s.qv += dt * w * s.v1
        A = hypot(s.v1, s.qv); s.A = A
        en = (s.v1 * cos(s.th) + s.qv * sin(s.th)) / max(A, 30.0)
        s.integ += s.ki * en * dt
        if s.integ > 80: s.integ = 80.0
        elif s.integ < -80: s.integ = -80.0
        s.th = (s.th + (s.w0 + s.integ + s.kp * en) * dt) % TWO_PI
        s.w = s.w0 + s.integ; s.f = s.w / TWO_PI


class Ring:
    """Running mean over the last n samples."""
    def __init__(s, n, x0=0.0): s.n = n; s.b = [x0] * n; s.k = 0; s.sum = x0 * n
    def push(s, x):
        s.sum += x - s.b[s.k]; s.b[s.k] = x; s.k = (s.k + 1) % s.n; return s.sum / s.n


def wrap(a):
    return (a + pi) % TWO_PI - pi


class Sim:
    def __init__(s, params=None, soc=0.6, ocv_fix=None, grid=None, state='island', want_grid=False,
                 irradiance=0.0, t_amb=30.0, seed=1):
        p = s.p = params or Params()
        s.rng = random.Random(seed)
        s.t = 0.0; s.n = 0
        s.grid = grid or Grid(); s.grid.state = s.grid.state if grid else 'off'
        s.loads = [[], [], []]; s.out_closed = [True, True, True]; s.out_cmd = [None, None, None]
        s.Gk = [0.0] * 3; s.ik = [0.0] * 3; s.io_k = [0.0] * 3
        # battery
        s.soc = soc; s.ocv_fix = ocv_fix; s.ocv = ocv_fix if ocv_fix else float(np.interp(soc, OCV_SOC, OCV_V)) * p.n_cells
        s.v_bat = s.ocv; s.i_bat = 0.0; s.contactor = True; s.v_bb = s.ocv; s.chg_permit = True; s.dis_permit = True
        s.i_chg_lim = p.i_chg_max; s.stages_ok = p.n_stage
        # rail and battery stage
        s.v_tgt = min(p.rail_max, max(p.rail_min, p.N * s.v_bat)); s.v_rail = s.v_tgt
        s.p_dab = 0.0; s.p_dab_cmd = 0.0; s.rail_int = 0.0; s.dab_at_limit = 0.0; s.dab_heat = 0.0; s.p_cap = 0.0; s.p_need = 0.0
        nw = 20; s.ma_v = Ring(nw, s.v_rail); s.ma_p = Ring(nw, 0.0); s.v_avg = s.v_rail; s.p_br_acc = 0.0; s.p_br_n = 0
        # solar
        s.G = [irradiance, irradiance]; s.t_amb = t_amb; s.Gfun = None
        vmp = p.pv_vmp * p.pv_modules
        s.v_pv = [vmp, vmp]; s.v_mppt = [vmp, vmp]; s.p_pv_k = [0.0, 0.0]; s.p_pv = 0.0; s.dv_cut = 0.0; s.boost_off = False
        s.mppt_dir = [1, 1]; s.mppt_last = [0.0, 0.0]; s.mppt_n = 0; s.p_pv_f = [0.0, 0.0]
        # AC side
        s.v_c = 0.0; s.i_L = 0.0; s.i_g = 0.0; s.relay_closed = False; s.relay_t = None; s.relay_to = None
        s.relay_arc = False; s.out_arc = [False] * 3; s.ig_prev = 0.0; s.io_prev = [0.0] * 3; s.shed_hold = 0.0
        s.bridge_on = True; s.bmode = 'volt'; s.u_act = 0.0; s.u_pend = 0.0
        s.theta = 0.0; s.w_inv = TWO_PI * 50; s.Vamp = 325.0; s.x1 = 0.0; s.x2 = 0.0; s.lim_active = 0
        s.xh1 = [0.0] * 3; s.xh2 = [0.0] * 3; s.fold = 1.0; s.v_d = 0.0; s.io_f = 0.0; s.fold_t = 0.0; s.p_avg = 0.0
        s.pll = PLL(2 * p.dt); s.pllg = PLL(2 * p.dt)
        s.A_slow = 325.0; s.f_slow = 50.0; s.dev_n = 0; s.rng_n = 0; s.f_n = 0
        s.I_cmd = 0.0; s.I_tgt = 0.0; s.res_hold = 0.0
        # supervisor
        s.state = state; s.want_grid = want_grid; s.qual_t = 0.0; s.match_t = 0.0; s.loss_times = []
        s.t_switch = None; s.t_state = 0.0; s.arm_t = 0.0
        s.ovl_t = [0.0] * 3; s.ovl2_t = [0.0] * 3; s.ovl3_t = [0.0] * 3; s.sag2_t = 0.0; s.sag_t = 0.0; s.short_t = 0.0; s.clear = None; s.lim_recent = 0.0
        n = 40
        s.r_v = Ring(n); s.r_ig = Ring(n); s.r_io = [Ring(n), Ring(n), Ring(n)]; s.r_iL = Ring(n); s.r_it = Ring(n)
        s.v_rms = 230.0; s.ig_rms = 0.0; s.io_rms = [0.0] * 3; s.it_rms = 0.0
        s.events = []; s.trip = None; s.hw_lim_n = 0; s.e_back = 0.0
        s.log = []; s.log_every = 4

    # ------------------------------------------------------------ helpers
    def ev(s, text): s.events.append((round(s.t, 4), text))

    def add(s, out, load): s.loads[out - 1].append(load); return load

    def pv_current(s, v, G, tc):
        p = s.p; ns = p.pv_modules
        isc = p.pv_isc * G * (1 + 0.0005 * (tc - 25)); a = 24.9 * ns / 9.0
        voc = p.pv_voc * ns * (1 - 0.0027 * (tc - 25)) + a * math.log(max(G, 1e-3))
        return max(0.0, isc * (1 - exp(min(40.0, (v - voc) / a))))

    def dab_loss(s, pw, v):
        n = max(1, min(s.stages_ok, int(abs(pw) / 3500.0) + 1))
        return n * 20.0 + 0.012 * abs(pw) + (pw / v) ** 2 * 0.030 / n

    def set_relay(s, close):
        p = s.p; j = s.rng.uniform(-p.t_jit, p.t_jit)
        s.relay_t = s.t + (p.t_close if close else p.t_open) + j; s.relay_to = close

    def hw_trip(s, why):
        if s.trip: return
        s.trip = why; s.state = 'tripped'; s.bridge_on = False; s.relay_closed = False; s.relay_t = None
        s.contactor = False; s.p_dab_cmd = 0.0; s.p_dab = 0.0; s.boost_off = True; s.ev('HARDWARE TRIP: ' + why)

    def to_island(s, why):
        s.bmode = 'volt'; s.theta = s.pll.th; s.w_inv = TWO_PI * min(51.0, max(49.0, s.f_slow)); s.Vamp = 325.0
        s.x1 = s.x2 = 0.0; s.res_hold = s.t + 0.02; s.xh1 = [0.0] * 3; s.xh2 = [0.0] * 3; s.set_relay(False); s.state = 'opening'; s.t_state = s.t
        s.loss_times.append(s.t); s.qual_t = 0.0; s.ev('grid lost (' + why + '): running from the inverter')

    # ------------------------------------------------------------ plant, every step
    def step(s):
        p = s.p; dt = p.dt; g = s.grid
        vsrc = g.update(s.t, dt, s.i_g)
        v = s.v_c; G = 0.0; isrc = 0.0
        for k in range(3):
            gk = 0.0; ik = 0.0
            if s.out_closed[k]:
                for ld in s.loads[k]:
                    if ld.on:
                        a, b = ld.pre(v, dt); gk += a; ik += b
                    else: ld.idle(dt)
            else:
                for ld in s.loads[k]: ld.idle(dt)
            s.Gk[k] = gk; s.ik[k] = ik; G += gk; isrc += ik
        # bridge
        if s.bridge_on:
            vr = s.v_rail * p.m_max; vb = s.u_act
            if abs(s.i_L) > p.i_hw:
                vb = v - copysign(150.0, s.i_L); s.hw_lim_n += 1
            vb = max(-vr, min(vr, vb))
            iL = (s.i_L + dt / p.L * (vb - v)) / (1 + dt * p.R_L / p.L)
            a = abs(iL); p_br = vb * iL + 20.0 + 3.7 * a + 0.016 * a * a
        else:
            if abs(s.i_L) > 0.5:
                vb = -copysign(s.v_rail, s.i_L)
                iL = s.i_L + dt / p.L * (vb - v)
                if iL * s.i_L < 0: iL = 0.0
            else: vb = v; iL = 0.0
            p_br = vb * iL
        s.i_L = iL
        # grid branch
        if s.relay_closed:
            if g.state == 'off': s.i_g = 0.0
            else:
                R = g.R + (g.r_nb if g.state == 'open' else 0.0)
                s.i_g = (s.i_g + dt / g.L * (vsrc - v)) / (1 + dt * R / g.L)
            if g.state != 'ok': s.e_back += -v * s.i_g * dt
            if s.relay_arc and (s.i_g * s.ig_prev <= 0.0 or abs(s.i_g) < 0.5):
                s.relay_closed = False; s.relay_arc = False; s.i_g = 0.0
            s.ig_prev = s.i_g
        else: s.i_g = 0.0
        # bus node
        if p.v_clamp and abs(v) > p.v_clamp:
            G += 1.0; isrc -= copysign(p.v_clamp, v)
        if p.C_d:
            G += 1.0 / p.R_d; isrc -= s.v_d / p.R_d
        v = (v + dt / p.C_f * (iL + s.i_g - isrc)) / (1 + dt * G / p.C_f); s.v_c = v
        if p.C_d: s.v_d += dt * (v - s.v_d) / (p.R_d * p.C_d)
        for k in range(3):
            io = s.Gk[k] * v + s.ik[k]
            if s.out_arc[k] and (io * s.io_prev[k] <= 0.0 or abs(io) < 0.5):
                s.out_closed[k] = False; s.out_arc[k] = False; io = 0.0
            s.io_prev[k] = io; s.io_k[k] = io
            if s.out_closed[k]:
                for ld in s.loads[k]:
                    if ld.on: ld.post(v, dt)
        s.v_gs = v if s.relay_closed else (vsrc if g.state == 'ok' else 0.0)
        # battery stage and battery
        s.p_dab += dt / p.tau_dab * (s.p_dab_cmd - s.p_dab)
        pt = s.p_dab + s.dab_loss(s.p_dab, s.v_bat) if abs(s.p_dab) > 1.0 else 0.0
        if s.contactor:
            s.i_bat = pt / s.v_bat; s.v_bat = s.ocv - s.i_bat * p.r_bat; s.v_bb = s.v_bat
            s.soc -= s.i_bat * dt / (3600.0 * p.cap_ah)
        else:
            s.i_bat = 0.0; s.v_bb -= dt * (pt / max(s.v_bb, 20.0)) / p.C_bb; s.v_bat = s.v_bb
        # solar strings
        ppv = 0.0; tc = s.t_amb + 30.0 * s.G[0]
        for k in (0, 1):
            Gk = s.G[k]
            if Gk <= 0.001: s.p_pv_k[k] = 0.0; continue
            if s.boost_off:
                ik_ = s.pv_current(s.v_rail, Gk, tc); pk = s.v_rail * ik_       # only the bypass diode conducts
            else:
                vref = s.v_mppt[k] + s.dv_cut
                s.v_pv[k] += dt / 3e-3 * (vref - s.v_pv[k])
                vp = min(s.v_pv[k], s.v_rail - 5.0)
                pk = vp * s.pv_current(vp, Gk, tc) * 0.985
            s.p_pv_k[k] = pk; ppv += pk
        s.p_pv = ppv
        # rail
        s.v_rail += dt * (s.p_dab + ppv - p_br - p.p_aux) / (p.C_rail * s.v_rail)
        s.p_br_acc += p_br; s.p_br_n += 1
        s.t += dt; s.n += 1
        if s.n % 2 == 0: s.ctrl()
        if s.n % 20 == 0: s.slow()
        if s.n % s.log_every == 0:
            s.log.append((s.t, v, iL, s.i_g, s.v_rail, s.p_dab, s.i_bat, s.v_bat, ppv, s.v_gs,
                          s.io_k[0], s.io_k[1], s.io_k[2], vsrc))

    # ------------------------------------------------------------ fast control, 20 kHz
    def ctrl(s):
        p = s.p; dtc = 2 * p.dt
        v = s.v_c; iL = s.i_L
        s.pll.update(v); s.pllg.update(s.v_gs)
        s.u_act = s.u_pend
        if not s.bridge_on: s.u_pend = 0.0; return
        if s.bmode == 'volt':
            if s.state == 'sync':
                dth = wrap(s.pllg.th - s.theta)
                s.w_inv = s.pllg.w + max(-9.4, min(9.4, 4.0 * dth))
            else:
                s.w_inv += dtc * 3.0 * (TWO_PI * 50 - s.w_inv)
            s.theta = (s.theta + s.w_inv * dtc) % TWO_PI
            fold = max(0.2, min(1.0, (s.v_rail - 345.0) / 35.0)); s.fold = fold
            amp = s.Vamp * fold
            vref = amp * sin(s.theta)
            e = vref - v
            s.io_f += 0.45 * (s.io_k[0] + s.io_k[1] + s.io_k[2] - s.i_g - s.io_f)
            iref = s.io_f + (p.C_f + p.C_d) * amp * s.w_inv * cos(s.theta) + p.kv * e + s.x1 + s.xh1[0] + s.xh1[1] + s.xh1[2]
            if iref > p.i_lim: iref = p.i_lim; s.lim_active += 1
            elif iref < -p.i_lim: iref = -p.i_lim; s.lim_active += 1
            else:
                if s.t > s.res_hold:
                    ee = max(-40.0, min(40.0, e))
                    s.x1 += dtc * (p.kr * ee - s.w_inv * s.w_inv * s.x2); s.x2 += dtc * s.x1
                    for j in (0, 1, 2):
                        wh = (2 * j + 3) * s.w_inv
                        s.xh1[j] += dtc * (p.kr_h * ee - wh * wh * s.xh2[j]); s.xh2[j] += dtc * s.xh1[j]
            s.u_pend = v + p.L / dtc * p.ki_cur * (iref - iL) + p.R_L * iL
        else:
            pl = s.pll
            s.A_slow += dtc / 0.1 * (pl.A - s.A_slow); s.f_slow += dtc / 0.2 * (pl.f - s.f_slow)
            ic = s.I_cmd
            if ic > 0: ic *= max(0.0, min(1.0, 1.0 - (s.v_rail - (s.v_tgt + 18.0)) / 15.0))
            iref = -SQ2 * ic * sin(pl.th)
            if iref > p.i_lim: iref = p.i_lim
            elif iref < -p.i_lim: iref = -p.i_lim
            s.u_pend = pl.v1 + p.L / dtc * p.ki_cur * (iref - iL) + p.R_L * iL
            if s.state == 'grid' and s.t > s.arm_t:
                # loss of grid: waveform far from where it should be, amplitude out of window, or frequency out of window
                if abs(v - s.A_slow * sin(pl.th)) > 0.25 * s.A_slow + 20.0: s.dev_n += 1
                else: s.dev_n = 0
                arms = pl.A / SQ2
                if arms < p.v_lo - 10 or arms > p.v_hi + 10: s.rng_n += 1
                else: s.rng_n = 0
                if pl.f < p.f_lo or pl.f > p.f_hi: s.f_n += 1
                else: s.f_n = 0
                if s.dev_n > 40: s.to_island('waveform')
                elif s.rng_n > 200: s.to_island('voltage %.0f V' % arms)
                elif s.f_n > 2000: s.to_island('frequency %.1f Hz' % pl.f)

    # ------------------------------------------------------------ slow control and supervisor, 2 kHz
    def slow(s):
        p = s.p; t = s.t; dts = 20 * p.dt
        if s.Gfun:
            gg = s.Gfun(t); s.G[0] = gg[0]; s.G[1] = gg[1]
        # measurements
        v = s.v_c
        s.v_rms = sqrt(max(0.0, s.r_v.push(v * v))); s.ig_rms = sqrt(max(0.0, s.r_ig.push(s.i_g * s.i_g)))
        it = 0.0
        for k in range(3):
            s.io_rms[k] = sqrt(max(0.0, s.r_io[k].push(s.io_k[k] ** 2))); it += s.io_k[k]
        s.it_rms = sqrt(max(0.0, s.r_it.push(it * it)))
        if not s.ocv_fix: s.ocv = float(np.interp(s.soc, OCV_SOC, OCV_V)) * p.n_cells
        if s.trip: return
        # hardware trips
        if s.v_rail > p.rail_trip: s.hw_trip('rail over-voltage %.0f V' % s.v_rail); return
        if abs(s.i_bat) > p.i_bat_trip: s.hw_trip('battery over-current %.0f A' % s.i_bat); return
        if s.v_bb > p.v_bat_trip: s.hw_trip('battery-side over-voltage %.0f V' % s.v_bb); return
        # relay contacts
        if s.relay_t is not None and t >= s.relay_t:
            if s.relay_to: s.relay_closed = True
            else: s.relay_arc = True
            s.relay_t = None
        for k in range(3):
            c = s.out_cmd[k]
            if c is not None and t >= c[0]:
                if c[1]: s.out_closed[k] = True
                else: s.out_arc[k] = True
                s.out_cmd[k] = None
        # ---- rail loop: the battery stages hold the rail
        vb = s.v_bat
        s.v_tgt += dts / 0.2 * (min(p.rail_max, max(p.rail_min, p.N * vb)) - s.v_tgt)
        s.v_avg = s.ma_v.push(s.v_rail)
        pff = s.ma_p.push(s.p_br_acc / max(1, s.p_br_n)) + p.p_aux - s.p_pv; s.p_br_acc = 0.0; s.p_br_n = 0; s.p_need = pff
        e = s.v_tgt - s.v_avg
        cmd = pff + p.rail_kp * e + s.rail_int
        s.p_cap = 0.0
        ef = s.v_tgt - s.v_rail
        if ef > p.rail_fast_band: cmd += p.rail_kfast * (ef - p.rail_fast_band)
        elif ef < -p.rail_fast_band: cmd += p.rail_kfast * (ef + p.rail_fast_band)
        # limits
        s.i_chg_lim += dts / 0.02 * (p.i_chg_max * max(0.0, min(1.0, (p.v_cv - vb) / 1.0)) - s.i_chg_lim)
        pmax = s.stages_ok * p.p_stage
        cont = min(pmax, p.i_dis_max * vb * 0.97)
        if s.p_dab > cont: s.dab_heat = min(p.t_peak, s.dab_heat + dts)
        else: s.dab_heat = max(0.0, s.dab_heat - dts / 5.0)
        pk = min(s.stages_ok * p.p_stage_peak, p.i_dis_peak * vb * 0.97) if s.dab_heat < p.t_peak else cont
        pd = pk if (s.dis_permit and vb > 76.0) else 0.0
        pc = min(pmax, s.i_chg_lim * vb) if (s.chg_permit and vb < 119.0) else 0.0
        if not s.contactor: pd = pd if vb > 76.0 else 0.0
        s.p_cap = pd
        if cmd > pd: cmd = pd; s.dab_at_limit += dts
        elif cmd < -pc: cmd = -pc; s.dab_at_limit = 0.0
        else:
            s.rail_int += p.rail_ki * e * dts; s.dab_at_limit = 0.0
        s.rail_int = max(-3000.0, min(3000.0, s.rail_int))
        s.p_dab_cmd = cmd
        # ---- solar: maximum-power tracking, and backing off when the rail has nowhere to send the power
        over = s.v_avg - (s.v_tgt + 8.0)
        s.dv_cut = max(0.0, min(90.0, s.dv_cut + 60.0 * over * dts))
        if s.v_rail > p.rail_boost_off and not s.boost_off: s.boost_off = True; s.ev('solar boost stopped: rail at %.0f V' % s.v_rail)
        elif s.boost_off and s.v_rail < s.v_tgt + 5.0: s.boost_off = False; s.dv_cut = max(s.dv_cut, 70.0)
        s.mppt_n += 1
        for k in (0, 1): s.p_pv_f[k] += dts / 0.02 * (s.p_pv_k[k] - s.p_pv_f[k])
        if s.mppt_n % 100 == 0 and s.dv_cut < 0.5 and not s.boost_off:
            for k in (0, 1):
                if s.p_pv_f[k] < s.mppt_last[k]: s.mppt_dir[k] = -s.mppt_dir[k]
                s.mppt_last[k] = s.p_pv_f[k]
                s.v_mppt[k] = max(250.0, min(s.v_rail - 15.0, s.v_mppt[k] + 3.0 * s.mppt_dir[k]))
        # ---- supervisor
        st = s.state
        if st == 'stopped': return
        if s.v_rail < p.rail_stop and s.bridge_on:
            s.bridge_on = False; s.state = 'stopped'; s.ev('STOPPED: rail fell to %.0f V' % s.v_rail); return
        s.lim_recent = 0.9 * s.lim_recent + (1.0 if s.lim_active else 0.0); s.lim_active = 0
        limiting = s.lim_recent > 2.0
        # grid qualification on the grid-side sensor
        ag = s.pllg.A / SQ2
        if p.v_lo <= ag <= p.v_hi and p.f_lo <= s.pllg.f <= p.f_hi: s.qual_t += dts
        else: s.qual_t = 0.0
        recent = sum(1 for x in s.loss_times if t - x < p.flicker_window)
        tq = p.t_qual * (1 if recent < p.flicker_n else 4 if recent < 2 * p.flicker_n else 16)

        if st == 'start':
            s.Vamp = min(325.0, 325.0 * (t - s.t_state) / 0.1)
            if t - s.t_state > 0.12: s.state = 'island'
        elif st == 'island' or st == 'sync':
            s.protect_outputs(dts, limiting)
            if s.state == 'clear': return
            if st == 'island':
                s.Vamp += max(-0.15, min(0.15, 325.0 - s.Vamp))
                if s.want_grid and s.qual_t >= tq and s.relay_t is None and not s.relay_closed:
                    s.state = 'sync'; s.match_t = 0.0; s.ev('grid qualified after %.1f s: synchronising' % tq)
            else:
                if s.qual_t == 0.0: s.state = 'island'; s.ev('grid went out of range while synchronising')
                else:
                    s.Vamp += max(-0.15, min(0.15, min(350.0, max(300.0, s.pllg.A)) - s.Vamp))
                    if abs(wrap(s.pllg.th - s.theta)) < 0.05 and abs(s.Vamp - s.pllg.A) < 30.0: s.match_t += dts
                    else: s.match_t = 0.0
                    if s.match_t > 0.06:
                        s.set_relay(True); s.t_switch = t + p.t_close; s.state = 'closing'
        elif st == 'closing':
            if t >= s.t_switch:
                s.bmode = 'curr'; s.state = 'grid'; s.arm_t = t + 0.02; s.t_state = t
                s.pll.th = s.theta; s.A_slow = s.pll.A; s.f_slow = s.pll.f; s.dev_n = s.rng_n = s.f_n = 0
                s.I_cmd = -s.it_rms; s.ev('grid connected: charging and passing the grid through')
        elif st == 'grid':
            s.protect_outputs(dts, False)
            # charging current asked from the grid, kept under the grid current limit
            p_acc = min(p.p_chg_set, s.i_chg_lim * vb, s.stages_ok * p.p_stage) if s.chg_permit else 0.0
            i_chg = max(0.0, p_acc - s.p_pv) / max(150.0, s.v_rms)
            head = p.i_grid_lim - s.it_rms
            tgt = min(i_chg, max(0.0, head))
            if head < 0 and p.assist: tgt = head
            if tgt > 0: tgt *= max(0.0, min(1.0, (s.v_rms - (p.v_lo + 10.0)) / 20.0))
            if s.v_avg > s.v_tgt + 6.0: tgt = min(tgt, s.I_cmd - 2.0)
            s.I_tgt = tgt
            if not s.contactor: tgt = max(0.0, min(10.0, 0.5 * (s.v_tgt - s.v_avg)))     # no battery: the bridge holds the rail
            s.I_tgt = tgt
            s.I_cmd += max(-2.0, min(0.05, tgt - s.I_cmd))
            if not s.want_grid:
                s.to_island('planned'); s.loss_times.pop()
        elif st == 'opening':
            if s.relay_t is None and not s.relay_closed and not s.relay_arc: s.state = 'island'; s.sag_t = 0.0; s.short_t = 0.0
        elif st == 'clear':
            c = s.clear; dtc_ = t - c['t0']
            if c['step'] == 0 and dtc_ >= 0.002:
                s.out_cmd[c['k']] = (t + p.t_open, False); c['step'] = 1
            elif c['step'] == 1 and dtc_ >= 0.002 + p.t_open + 0.003:
                s.bridge_on = True; s.bmode = 'volt'; s.x1 = s.x2 = 0.0; s.res_hold = t + 0.04; s.xh1 = [0.0] * 3; s.xh2 = [0.0] * 3; s.Vamp = 0.0; s.state = 'start'; s.t_state = t - 0.08
                s.ev('restarted after clearing output %d' % (c['k'] + 1)); s.short_t = 0.0; s.sag_t = 0.0

    def protect_outputs(s, dts, limiting):
        p = s.p; t = s.t
        for k in range(3):
            if not s.out_closed[k] or s.out_cmd[k] or s.out_arc[k]: continue
            r = s.io_rms[k] / p.out_rating[k]
            s.ovl_t[k] = s.ovl_t[k] + dts if r > 1.5 else 0.0
            s.ovl3_t[k] = s.ovl3_t[k] + dts if r > 2.5 else 0.0
            s.ovl2_t[k] = s.ovl2_t[k] + dts if r > 1.1 else max(0.0, s.ovl2_t[k] - dts)
            if s.ovl_t[k] > 2.0 or s.ovl2_t[k] > 5.0 or s.ovl3_t[k] > 0.5:
                s.out_cmd[k] = (t + p.t_open, False); s.ev('output %d shed: overload %.0f%% of rating' % (k + 1, 100 * r))
            elif s.soc < p.shed_soc[k] and s.state != 'grid':
                s.out_cmd[k] = (t + p.t_open, False); s.ev('output %d shed: battery at %.0f%%' % (k + 1, 100 * s.soc))
        if s.state == 'grid': return
        # collapsed output: a short circuit on one output
        if limiting and s.v_rms < 0.4 * 230: s.short_t += dts
        else: s.short_t = 0.0
        if s.short_t > 0.02:
            k = max(range(3), key=lambda j: s.io_rms[j] if s.out_closed[j] else -1)
            s.bridge_on = False; s.clear = {'k': k, 't0': t, 'step': 0}; s.state = 'clear'
            s.ev('short circuit: bridge stopped, opening output %d' % (k + 1)); return
        # sagging output or battery stages at their limit: shed by priority, output 3 first
        if s.dab_at_limit > 0.003 and s.p_need > 0.98 * s.p_cap and s.v_rail < s.v_tgt - 25.0 and t > s.shed_hold and t > 0.05:
            for k in (2, 1, 0):
                if s.out_closed[k] and not s.out_cmd[k] and not s.out_arc[k]:
                    s.out_cmd[k] = (t + p.t_open, False); s.shed_hold = t + 0.03
                    s.ev('output %d shed at once: battery stages at their limit and the rail falling' % (k + 1)); break
        if s.dab_heat > 0.8 * p.t_peak and t > s.shed_hold:
            for k in (2, 1, 0):
                if s.out_closed[k] and not s.out_cmd[k] and not s.out_arc[k]:
                    s.out_cmd[k] = (t + p.t_open, False); s.shed_hold = t + 0.1
                    s.ev('output %d shed: battery stages above their continuous rating for %.1f s' % (k + 1, s.dab_heat)); break
        if (limiting and s.v_rms < 0.8 * 230) or s.dab_at_limit > 0.05: s.sag_t += dts
        else: s.sag_t = max(0.0, s.sag_t - dts)
        if limiting and s.v_rms < 0.9 * 230: s.sag2_t += dts
        else: s.sag2_t = max(0.0, s.sag2_t - dts)
        if s.fold < 0.7: s.fold_t += dts
        else: s.fold_t = 0.0
        if s.fold_t > 0.06:
            s.bridge_on = False; s.state = 'stopped'; s.ev('STOPPED: the rail cannot be held (%.0f V)' % s.v_rail); return
        if s.sag_t > 0.4 or s.sag2_t > 2.0:
            for k in (2, 1, 0):
                if s.out_closed[k] and not s.out_cmd[k] and not s.out_arc[k]:
                    s.out_cmd[k] = (t + p.t_open, False); s.sag_t = 0.0; s.sag2_t = 0.0
                    s.ev('output %d shed: inverter at its limit' % (k + 1)); break

    # ------------------------------------------------------------ run
    def run(s, T, events=()):
        evs = sorted(events, key=lambda x: x[0]); i = 0; nsteps = int(round(T / s.p.dt))
        for _ in range(nsteps):
            while i < len(evs) and evs[i][0] <= s.t:
                evs[i][1](s); i += 1
            s.step()
        a = np.array(s.log, dtype=np.float64)
        cols = 't v_c i_L i_g v_rail p_dab i_bat v_bat p_pv v_gs io1 io2 io3 v_src'.split()
        return {c: a[:, j] for j, c in enumerate(cols)}
