#!/usr/bin/env python3
"""Design calculations for the wound parts of the main unit.

Covers the battery-stage transformer and series inductor (three of each), the solar boost
inductor (two) and the output filter inductor (two). Writes results.md and the drawings.

Run:  python3 design.py

Every figure is a calculation from datasheet values. Nothing here has been built or measured.
The sources of the core and material data are listed in README.md.
"""
import math
import os
import numpy as np
from scipy.special import jv

HERE = os.path.dirname(os.path.abspath(__file__))
MU0 = 4e-7 * math.pi
T_CU = 100.0                      # copper temperature assumed for every resistance (deg C)


def rho_cu(t=T_CU):
    return 1.724e-8 * (1 + 0.00393 * (t - 20.0))


def skin(f, t=T_CU):
    return math.sqrt(rho_cu(t) / (math.pi * f * MU0))


# --------------------------------------------------------------------------------------
# Requirements, from docs/design.md and sim/
# --------------------------------------------------------------------------------------
F_DAB = 50e3                      # battery stage switching frequency
N1, N2 = 5, 21                    # battery-side and rail-side turns: ratio 4.2
RATIO = N2 / N1
LS_BAT = 3.0e-6                   # series inductance seen from the battery side
P_STAGE = 4300.0
F_SW = 20e3                       # solar stage and output bridge switching frequency
L_BOOST, I_BOOST, I_BOOST_SAT = 0.8e-3, 18.0, 28.0
L_FILT, I_FILT, I_FILT_SAT = 0.35e-3, 55.0, 90.0

# --------------------------------------------------------------------------------------
# Core materials
# --------------------------------------------------------------------------------------
# Ferrite N87 at 100 C. Fitted to the datasheet's typical points: 57 kW/m3 at 25 kHz 200 mT,
# 375 kW/m3 at 100 kHz 200 mT, and the loss-against-flux graph (slope 2.6).
N87 = dict(alpha=1.359, beta=2.6)
N87["k"] = 375e3 / (100e3 ** N87["alpha"] * 0.2 ** N87["beta"])      # W/m3, f in Hz, B in T
N87_BSAT = 0.32                   # T at 100 C, the figure the E 65 datasheet gives
N87_MAX_OVER_TYP = 1.4            # guaranteed maximum loss over typical, from the core datasheets

# Amorphous alloy 2605SA1 cut cores: W/kg = 6.5 f(kHz)^1.51 B^1.74. The core drawing's test
# limit (1.38 W/kg at 16 kHz, 0.037 T) lies on this line.
AMO = dict(alpha=1.51, beta=1.74)
AMO["k"] = 6.5 / 1e3 ** AMO["alpha"]                                  # W/kg, f in Hz
AMO_BSAT, AMO_BKNEE, AMO_DENS, AMO_STACK = 1.56, 1.30, 7180.0, 0.82


def igse(mat, b, f):
    """Core loss for one period of a flux waveform b (samples, tesla) with no minor loops.

    Improved generalised Steinmetz equation. Result in the units of mat["k"].
    """
    a, be = mat["alpha"], mat["beta"]
    th = (np.arange(4000) + 0.5) * 2 * math.pi / 4000
    ki = mat["k"] / ((2 * math.pi) ** (a - 1) * np.sum(np.abs(np.cos(th)) ** a) * (2 * math.pi / 4000) * 2 ** (be - a))
    n = len(b)
    dbdt = (np.roll(b, -1) - b) * n * f
    return float(ki * (b.max() - b.min()) ** (be - a) * np.mean(np.abs(dbdt) ** a))


def igse_triangle(mat, db_pp, f, duty):
    """The same for a triangle wave that rises for duty and falls for the rest of the period."""
    n = 2000
    k = int(round(n * min(max(duty, 0.02), 0.98)))
    b = np.concatenate([np.linspace(0, db_pp, k, endpoint=False), np.linspace(db_pp, 0, n - k, endpoint=False)])
    return igse(mat, b, f)


# --------------------------------------------------------------------------------------
# Copper loss helpers
# --------------------------------------------------------------------------------------
def layer_loss(h, width, length, ha, hb, f):
    """Heat in one foil layer of thickness h lying between surface fields ha and hb (A/m, peak).

    One-dimensional solution (Dowell; Vandelac and Ziogas). width x length is the foil's face.
    """
    d = skin(f)
    v = h / d
    den = math.cosh(2 * v) - math.cos(2 * v)
    f1 = (math.sinh(2 * v) + math.sin(2 * v)) / den
    f2 = (math.sinh(v) * math.cos(v) + math.cosh(v) * math.sin(v)) / den
    return rho_cu() / (2 * d) * ((ha * ha + hb * hb) * f1 - 4 * ha * hb * f2) * width * length


def strand_factor(d, f):
    """Heat per metre of a round wire of diameter d in a field across it, per (A/m peak) squared.

    Exact for an isolated round wire at any ratio of diameter to skin depth.
    """
    z = (1 - 1j) * (d / 2) / skin(f)
    return float(-2 * math.pi * rho_cu() * (z * jv(1, z) / jv(0, z)).real)


def litz_layer_loss(n_strands, d_strand, length, ha, hb, f):
    """Heat in a layer of litz wire whose strands see a field that runs from ha to hb across it."""
    h2 = (ha * ha + ha * hb + hb * hb) / 3.0
    return n_strands * strand_factor(d_strand, f) * h2 * length


def fringe_sum(layers, u_gap):
    """Sum of field squared over the turns near one gap, times nothing else (A2/m2).

    layers is a list of (y, [z...]): y is the distance from the core surface to the wire centre,
    z the distance of each turn from the gap along the leg (metres). Beyond a gap length or so
    the field of a gap carrying u_gap ampere-turns across it is u_gap / (pi r).
    """
    s = 0.0
    for y, zs in layers:
        for z in zs:
            r2 = max(y * y + z * z, (1.5e-3) ** 2)
            s += (u_gap / math.pi) ** 2 / r2
    return s


def fringing_factor(lg_each, ac, g):
    """How much the flux spreading at a gap raises the inductance (McLyman)."""
    return 1 + lg_each / math.sqrt(ac) * math.log(2 * g / lg_each)


def gap_for(l, n, ac, g, n_gaps, lm_over_mu=0.0):
    """Total gap length that gives inductance l with n turns, allowing for the spreading flux."""
    lg = MU0 * n * n * ac / l
    for _ in range(40):
        f = fringing_factor(lg / n_gaps, ac, g)
        lg = MU0 * n * n * ac * f / l - lm_over_mu
    return lg, f


def centred(n, pitch, skip=0.0):
    """Positions of n turns at a given pitch, centred on the gap, leaving +-skip clear."""
    if skip > 0:
        half = n // 2
        side = [skip + pitch * (i + 0.5) for i in range(half)]
        return [-z for z in side] + side + ([0.0] if n % 2 else [])
    return [pitch * (i - (n - 1) / 2) for i in range(n)]


# --------------------------------------------------------------------------------------
# Battery-stage waveform (currents on the battery side)
# --------------------------------------------------------------------------------------
def dab_wave(vb, vr, p, ls=LS_BAT, n=2880):
    th = (np.arange(n) + 0.5) * 2 * math.pi / n
    v1 = np.where(th < math.pi, vb, -vb)
    v2 = vr / RATIO

    def wave(phi):
        s = np.where(((th - phi) % (2 * math.pi)) < math.pi, v2, -v2)
        i = np.cumsum((v1 - s) / (2 * math.pi * F_DAB * ls) * (2 * math.pi / n))
        return i - i.mean()

    lo, hi = 0.0, math.pi / 2
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        if (v1 * wave(mid)).mean() < p:
            lo = mid
        else:
            hi = mid
    i = wave(hi)
    spec = np.abs(np.fft.rfft(i)) * 2 / n
    harm = [(k, float(spec[k])) for k in range(1, 60, 2)]
    return dict(i=i, rms=float(np.sqrt((i * i).mean())), pk=float(np.abs(i).max()), harm=harm,
                phi=math.degrees(hi))


CASES = [  # name, battery V, rail V, power into the stage (W), continuous?
    ("Battery low, 80 V; rail 420 V; 4.3 kW", 80.0, 420.0, 4380.0, True),
    ("Battery 96 V; rail 420 V; 4.3 kW", 96.0, 420.0, 4380.0, True),
    ("Battery 105 V; rail 441 V; 4.3 kW", 105.0, 441.0, 4380.0, True),
    ("Battery full, 117 V; rail 470 V; 4.3 kW", 117.0, 470.0, 4380.0, True),
    ("Battery low, 80 V; rail 420 V; 5.2 kW for 1 s", 80.0, 420.0, 5300.0, False),
    ("Abnormal: 80 V with the rail at 470 V; 4.3 kW", 80.0, 470.0, 4380.0, False),
]

# --------------------------------------------------------------------------------------
# Part 1: transformer on E 65/32/27
# --------------------------------------------------------------------------------------
E65 = dict(name="E 65/32/27", le=0.147, ae=535e-6, amin=529e-6, ve=78.65e-6, mass=0.394, mu_e=1700,
           tube=(23.0e-3, 30.2e-3), width=41.6e-3, build=10.2e-3, leg=(20.0e-3, 27.4e-3), window_len=44.4e-3)
LITZ = dict(n=420, d=0.10e-3, od=3.15e-3)               # triple-insulated litz, 420 strands of 0.1 mm
LITZ["cu"] = LITZ["n"] * math.pi * LITZ["d"] ** 2 / 4
LITZ_LAY = 1.03                                         # extra strand length from the twist
FOIL_W = 38e-3
FOIL_T = 0.25e-3                                        # chosen from the sweep in the report
FOIL_INS = 0.06e-3                                      # one layer of tape between foil turns
TAPE = 0.12e-3                                          # two layers of tape between windings
S1, S2 = 10, 11                                         # rail winding halves, inside and outside the foil
SHIM = 0.05e-3                                          # spacer in each leg


def turn_len(core, r):
    a, b = core["tube"]
    return 2 * (a + b) + 2 * math.pi * r


def rth_ferrite(ve):
    """Thermal resistance of a wound ferrite part in still air (K/W), from its core volume."""
    return 53.0 * (ve * 1e6) ** -0.54


FORCED = 0.4      # moving air across the part: the same factor the temperature study uses


def transformer(foil_t):
    c = E65
    r = 0.0
    stack = []                                           # (kind, mid radius, thickness)
    r += LITZ["od"]; stack.append(("s1", r - LITZ["od"] / 2))
    r += TAPE
    foil_r = []
    for _ in range(N1):
        foil_r.append(r + foil_t / 2)
        r += foil_t + FOIL_INS
    r += TAPE
    stack.append(("s2", r + LITZ["od"] / 2)); r += LITZ["od"]
    build = r + 0.18e-3
    len_s1 = S1 * turn_len(c, stack[0][1]); len_s2 = S2 * turn_len(c, stack[1][1])
    len_p = [turn_len(c, x) for x in foil_r]
    r_sec_dc = rho_cu() * (len_s1 + len_s2) * LITZ_LAY / LITZ["cu"]
    r_pri_dc = rho_cu() * sum(len_p) / (FOIL_W * foil_t)
    # leakage, seen from the rail side: field energy in the windings and the tape between them
    mlt = float(np.mean(len_p))
    gaps = 2 * (TAPE + 0.25e-3)                          # tape plus the litz jacket and enamel
    l_leak = MU0 * N2 ** 2 * mlt / (4 * c["width"]) * ((2 * LITZ["od"] + N1 * (foil_t + FOIL_INS)) / 3 + gaps)
    al = MU0 * c["ae"] / (c["le"] / c["mu_e"] + 2 * SHIM)
    lm = N1 ** 2 * al
    out = dict(foil_t=foil_t, build=build, r_pri_dc=r_pri_dc, r_sec_dc=r_sec_dc, l_leak=l_leak, al=al, lm=lm,
               len_sec=len_s1 + len_s2, len_pri=sum(len_p), rows=[])
    for name, vb, vr, p, cont in CASES:
        w = dab_wave(vb, vr, p)
        b_pk = vb / (4 * N1 * F_DAB * c["ae"])
        n = 400
        tri = np.concatenate([np.linspace(-b_pk, b_pk, n, endpoint=False), np.linspace(b_pk, -b_pk, n, endpoint=False)])
        p_core = igse(N87, tri, F_DAB) * c["ve"]
        p_pri = p_sec = 0.0
        for k, i1 in w["harm"]:
            f = k * F_DAB
            i2 = i1 / RATIO
            mmf = -S1 * i2                               # ampere-turns enclosed after the inner rail half
            p_sec += litz_layer_loss(LITZ["n"], LITZ["d"], len_s1 * LITZ_LAY, 0.0, mmf / c["width"], f)
            for x in len_p:
                p_pri += layer_loss(foil_t, FOIL_W, x, mmf / FOIL_W, (mmf + i1) / FOIL_W, f)
                mmf += i1
            p_sec += litz_layer_loss(LITZ["n"], LITZ["d"], len_s2 * LITZ_LAY, mmf / c["width"], 0.0, f)
        i2r = w["rms"] / RATIO
        p_sec += r_sec_dc * i2r * i2r                    # the strands are far thinner than the skin depth
        total = p_core + p_pri + p_sec
        out["rows"].append(dict(name=name, vb=vb, vr=vr, cont=cont, i1=w["rms"], i1pk=w["pk"], i2=i2r, b=b_pk,
                                core=p_core, pri=p_pri, sec=p_sec, total=total,
                                r_pri_ac=p_pri / w["rms"] ** 2, r_sec_ac=p_sec / i2r ** 2, wave=w))
    return out


# --------------------------------------------------------------------------------------
# Part 2: series inductor on a gapped E 65/32/27
# --------------------------------------------------------------------------------------
SER = dict(n=12, al=360e-9, gap=2.5e-3, spacer=3.0e-3, layers=2)   # catalogue gapped core: 2.5 mm, 360 nH


def series_inductor(n=SER["n"], al=SER["al"], gap=SER["gap"], spacer=SER["spacer"], layers=SER["layers"]):
    c = E65
    l = n * n * al
    per = n // layers
    wall = 1.5e-3                                        # coil former wall and its clearance on the leg
    ys = [wall + spacer + LITZ["od"] * (k + 0.5) + 0.1e-3 * k for k in range(layers)]
    lay = [(y, centred(per, LITZ["od"] + 0.05e-3)) for y in ys]
    lens = [per * turn_len(c, spacer + LITZ["od"] * (k + 0.5)) for k in range(layers)]
    length = sum(lens)
    r_dc = rho_cu() * length * LITZ_LAY / LITZ["cu"]
    build = spacer + layers * LITZ["od"] + 0.1e-3 * (layers - 1) + 0.18e-3
    out = dict(n=n, l=l, gap=gap, r_dc=r_dc, build=build, length=length, rows=[],
               b_sat_i=N87_BSAT * n * c["amin"] / l, b30=l * 30.0 / (n * c["amin"]))
    for name, vb, vr, p, cont in CASES:
        w = dab_wave(vb, vr, p)
        i = w["i"] / RATIO
        b = l * i / (n * c["ae"])
        p_core = igse(N87, b, F_DAB) * c["ve"]
        p_fr = 0.0
        for k, i1 in w["harm"]:
            u = n * i1 / RATIO
            p_fr += LITZ["n"] * strand_factor(LITZ["d"], k * F_DAB) * fringe_sum(lay, u) * (length / n) * LITZ_LAY
        i2 = w["rms"] / RATIO
        p_cu = r_dc * i2 * i2
        out["rows"].append(dict(name=name, cont=cont, i=i2, ipk=w["pk"] / RATIO, b=float(np.abs(b).max()),
                                core=p_core, cu=p_cu, fringe=p_fr, total=p_core + p_cu + p_fr))
    return out


# --------------------------------------------------------------------------------------
# Parts 3 and 4: inductors on amorphous cut cores
# --------------------------------------------------------------------------------------
def amcc(name, a, b, c, d, bob_a, bob_b, bob_flange, bob_h, bob_wall):
    ac = a * d * AMO_STACK
    lm = 2 * (b + c) + 4 * a
    return dict(name=name, a=a, b=b, c=c, d=d, ac=ac, lm=lm, mass=ac * lm * AMO_DENS,
                bob_a=bob_a, bob_b=bob_b, bob_h=bob_h, bob_wall=bob_wall,
                room=(bob_flange - bob_a) / 2 - bob_wall,               # winding depth inside the flange
                clear=((bob_a - a) + (bob_b - d)) / 4)                  # mean gap between core and former


AMCC = {
    "AMCC-50": amcc("AMCC-50", 16e-3, 20e-3, 70e-3, 25e-3, 17.9e-3, 26.3e-3, 36.6e-3, 65.6e-3, 1.2e-3),
    "AMCC-63": amcc("AMCC-63", 16e-3, 20e-3, 70e-3, 30e-3, 17.9e-3, 31.4e-3, 36.6e-3, 65.6e-3, 1.2e-3),
    "AMCC-80": amcc("AMCC-80", 16e-3, 20e-3, 70e-3, 40e-3, 17.9e-3, 42.2e-3, 36.6e-3, 65.6e-3, 1.2e-3),
    "AMCC-100": amcc("AMCC-100", 16e-3, 20e-3, 70e-3, 45e-3, 17.9e-3, 47.4e-3, 36.6e-3, 65.6e-3, 1.2e-3),
    "AMCC-125": amcc("AMCC-125", 19e-3, 25e-3, 83e-3, 35e-3, 20.6e-3, 36.9e-3, 44.0e-3, 78.7e-3, 1.4e-3),
}
K_GAP = 0.0388        # McLyman's gap-loss constant for a cut core with a coil on each leg


def gap_loss(core, lg_total, f, b_ac):
    """Heat in the core faces from flux spreading at the gaps (McLyman). A rough figure."""
    return K_GAP * (core["d"] * 100) * (lg_total * 100) * f * b_ac ** 2


def bobbin_turn_len(core, r):
    return 2 * (core["bob_a"] + core["bob_b"] + 4 * core["bob_wall"]) + 2 * math.pi * r


def rise_surface(p, area):
    """Temperature rise of a wound part in still air from its surface area (McLyman)."""
    return (p * 1e3 / (area * 1e4)) ** 0.833


def ccore_area(core, depth):
    """Outside surface of the assembled inductor, taken as a box around core and coils."""
    w = core["b"] + 2 * core["a"] + 2 * depth
    t = core["d"] + 2 * depth
    h = core["c"] + 2 * core["a"]
    return 2 * (w * t + w * h + t * h), (w, t, h)


BOOST_WIRE = dict(n=100, d=0.30e-3, od=3.85e-3)
BOOST_WIRE["cu"] = BOOST_WIRE["n"] * math.pi * BOOST_WIRE["d"] ** 2 / 4


def boost(core_name="AMCC-63", n=60, wire=BOOST_WIRE, solid_d=None):
    """Solar boost inductor. solid_d swaps the litz for one solid round wire, for comparison."""
    c = AMCC[core_name]
    per_bob = n // 2
    od = wire["od"] if solid_d is None else solid_d + 0.13e-3
    cu = wire["cu"] if solid_d is None else math.pi * solid_d ** 2 / 4
    per_layer = int(c["bob_h"] / od) - 1
    layers = math.ceil(per_bob / per_layer)
    depth = layers * od + 0.1e-3 * (layers - 1)
    lay, length, left = [], 0.0, per_bob
    for k in range(layers):
        t = min(per_layer, left); left -= t
        y = c["clear"] + c["bob_wall"] + od * (k + 0.5) + 0.1e-3 * k
        lay.append((y, centred(t, od + 0.05e-3)))
        length += t * bobbin_turn_len(c, od * (k + 0.5))
    length *= 2
    r_dc = rho_cu() * length * (LITZ_LAY if solid_d is None else 1.0) / cu
    lg, fr = gap_for(L_BOOST, n, c["ac"], c["c"], 2)
    area, box = ccore_area(c, c["bob_wall"] + c["clear"] + depth)
    out = dict(core=core_name, n=n, per_layer=per_layer, layers=layers, depth=depth, room=c["room"],
               fits=depth <= c["room"], r_dc=r_dc, length=length, lg=lg, fr=fr, cu=cu, od=od,
               b_sat=L_BOOST * I_BOOST_SAT / (n * c["ac"]), i_knee=AMO_BKNEE * n * c["ac"] / L_BOOST,
               area=area, box=box, mass=c["mass"], rows=[])
    for v_in, v_rail in ((235.0, 470.0), (300.0, 450.0), (330.0, 450.0), (378.0, 450.0), (410.0, 450.0)):
        duty = 1 - v_in / v_rail
        di = v_in * duty / (L_BOOST * F_SW)
        db = L_BOOST * di / (n * c["ac"])
        p_core = igse_triangle(AMO, db, F_SW, duty) * c["mass"]
        p_gap = gap_loss(c, lg, F_SW, db / 2)
        # the triangle's harmonics: amplitude of the k-th is 2 di sin(k pi D) / (pi^2 k^2 D (1 - D))
        p_fr = p_ac = 0.0
        for k in range(1, 30):
            ik = 2 * di * abs(math.sin(k * math.pi * duty)) / (math.pi ** 2 * k ** 2 * duty * (1 - duty)) / 2
            u = n * ik / 2                               # two gaps share the ampere-turns
            if solid_d is None:
                sf = wire["n"] * strand_factor(wire["d"], k * F_SW) * LITZ_LAY
            else:
                sf = strand_factor(solid_d, k * F_SW)
            p_fr += 2 * sf * fringe_sum(lay, u) * (length / n)
        p_dc = r_dc * I_BOOST ** 2
        p_rip = r_dc * di * di / 12 * (1.0 if solid_d is None else 10.0)
        total = p_dc + p_rip + p_core + p_gap + p_fr
        out["rows"].append(dict(v_in=v_in, v_rail=v_rail, di=di, b_ac=db / 2, core=p_core, gap=p_gap, fringe=p_fr,
                                dc=p_dc, rip=p_rip, total=total, rise=rise_surface(total, area)))
    return out


FILT_WIRE = dict(w=5.6e-3, t=4.0e-3, enamel=0.15e-3, corner=0.8e-3)
FILT_WIRE["cu"] = FILT_WIRE["w"] * FILT_WIRE["t"] - (4 - math.pi) * FILT_WIRE["corner"] ** 2


def filter_inductor(core_name="AMCC-125", n=44, wire=FILT_WIRE, skip=6e-3, spacer=1.0e-3, v_rail=450.0):
    """Output filter inductor: flat wire, two layers on each of two coil formers.

    skip is the half-width of the band left clear of copper over the gap on the inner layer.
    """
    c = AMCC[core_name]
    per_bob = n // 2
    pitch = wire["w"] + wire["enamel"] + 0.05e-3
    tt = wire["t"] + wire["enamel"]
    outer_max = int(c["bob_h"] / pitch) - 1
    inner_max = 2 * int((c["bob_h"] / 2 - skip) / pitch) if skip > 0 else outer_max
    n_out = min(outer_max, per_bob - min(inner_max, per_bob // 2 * 2))
    n_out = min(outer_max, max(n_out, per_bob - inner_max))
    n_in = per_bob - n_out
    y_in = c["clear"] + c["bob_wall"] + spacer + tt / 2
    y_out = y_in + tt + 0.2e-3
    lay = [(y_in, centred(n_in, pitch, skip)), (y_out, centred(n_out, pitch))]
    depth = spacer + 2 * tt + 0.2e-3
    length = 2 * (n_in * bobbin_turn_len(c, spacer + tt / 2) + n_out * bobbin_turn_len(c, spacer + 1.5 * tt + 0.2e-3))
    r_dc = rho_cu() * length / wire["cu"]
    lg, fr = gap_for(L_FILT, n, c["ac"], c["c"], 2)
    area, box = ccore_area(c, c["bob_wall"] + c["clear"] + depth)
    # ripple over the mains cycle: the bridge duty follows the sine wave
    m = math.sqrt(2) * 230.0 / v_rail
    th = (np.arange(400) + 0.5) * math.pi / 400
    duty = m * np.sin(th)
    di = v_rail * duty * (1 - duty) / (2 * L_FILT * F_SW)       # two inductors in series share the voltage
    db = L_FILT * di / (n * c["ac"])
    p_core = float(np.mean([igse_triangle(AMO, x, F_SW, dd) for x, dd in zip(db[::8], duty[::8])])) * c["mass"]
    p_gap = float(np.mean(gap_loss(c, lg, F_SW, db / 2)))
    # copper near the gaps: each flat wire treated as a round one of the same perimeter, thick
    # against the skin depth. Pessimistic, because neighbouring turns shield one another.
    d_eq = 2 * (wire["w"] + wire["t"]) / math.pi
    p_fr = 0.0
    di2 = float(np.mean(di ** 2))
    for k in range(1, 12):
        # take the ripple as a symmetrical triangle: k-th harmonic 8/(pi^2 k^2) of half the peak-to-peak
        if k % 2 == 0:
            continue
        ik2 = (8 / (math.pi ** 2 * k ** 2)) ** 2 * di2 / 4
        p_fr += 2 * strand_factor(d_eq, k * F_SW) * fringe_sum(lay, 1.0) * (n / 2) ** 2 * ik2 * (length / n)
    # ripple current in the two layers by the one-dimensional method
    por = math.sqrt(n_out * wire["w"] / c["bob_h"])
    v = wire["t"] / skin(F_SW) * por
    fr_ac = v * ((math.sinh(2 * v) + math.sin(2 * v)) / (math.cosh(2 * v) - math.cos(2 * v))
                 + 2 * (2 ** 2 - 1) / 3 * (math.sinh(v) - math.sin(v)) / (math.cosh(v) + math.cos(v)))
    p_rip = r_dc * fr_ac * di2 / 12
    p_50 = r_dc * I_FILT ** 2
    total = p_50 + p_rip + p_core + p_gap + p_fr
    return dict(core=core_name, n=n, n_in=n_in, n_out=n_out, outer_max=outer_max, depth=depth, room=c["room"],
                fits=depth <= c["room"] and n_out <= outer_max, r_dc=r_dc, length=length, lg=lg, fr=fr,
                b_rated=L_FILT * math.sqrt(2) * I_FILT / (n * c["ac"]), b_sat=L_FILT * I_FILT_SAT / (n * c["ac"]),
                i_knee=AMO_BKNEE * n * c["ac"] / L_FILT, di_max=float(di.max()), di_rms=math.sqrt(di2 / 12),
                core_w=p_core, gap_w=p_gap, fringe_w=p_fr, rip_w=p_rip, p50=p_50, total=total, area=area, box=box,
                rise=rise_surface(total, area), mass=c["mass"], skip=skip, spacer=spacer, lay=lay,
                window_spare=c["b"] - 2 * (c["clear"] + c["bob_wall"] + depth))


# --------------------------------------------------------------------------------------
# Report
# --------------------------------------------------------------------------------------
def table(head, rows):
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    out += ["| " + " | ".join(str(x) for x in r) + " |" for r in rows]
    return "\n".join(out) + "\n"


def f1(x): return f"{x:.1f}"
def f2(x): return f"{x:.2f}"
def mm(x): return f"{x * 1e3:.1f}"
def mohm(x): return f"{x * 1e3:.1f}"


def report():
    o = []
    w = o.append
    w("# Wound parts: calculation results\n")
    w("Generated by `design.py`. Do not edit by hand. Every figure is calculated from datasheet values; "
      "nothing has been built or measured. Copper is taken at 100 °C and ferrite at its 100 °C typical loss.\n")

    # ---- transformer ----
    w("## 1. Battery-stage transformer\n")
    sweep = [transformer(t) for t in (0.15e-3, 0.20e-3, 0.25e-3, 0.30e-3, 0.40e-3, 0.50e-3)]
    w("Core E 65/32/27 in N87, 5 turns of copper foil between two halves of a 21-turn litz winding.\n")
    w("### Foil thickness\n")
    w("Heat in the foil winding at the two ends of the battery range, for foil 38 mm wide. Thicker foil has less "
      "resistance to steady current but the 50 kHz current crowds to its surfaces.\n")
    w(table(["Foil thickness (mm)", "Resistance to steady current (mΩ)", "Foil heat at 80 V (W)",
             "Foil heat at 117 V (W)", "Winding depth (mm)"],
            [[f2(s["foil_t"] * 1e3), f2(s["r_pri_dc"] * 1e3), f1(s["rows"][0]["pri"]), f1(s["rows"][3]["pri"]),
              mm(s["build"])] for s in sweep]))
    tx = transformer(FOIL_T)
    w(f"Chosen: {FOIL_T * 1e3:.2f} mm. Winding depth {mm(tx['build'])} mm of the {mm(E65['build'])} mm the coil former allows.\n")
    w("### Operating points\n")
    w(table(["Case", "Battery-side current (A RMS)", "Peak (A)", "Rail-side current (A RMS)", "Core flux (T peak)",
             "Core (W)", "Foil (W)", "Litz (W)", "Total (W)"],
            [[r["name"], f1(r["i1"]), f1(r["i1pk"]), f1(r["i2"]), f"{r['b']:.3f}", f1(r["core"]), f1(r["pri"]),
              f1(r["sec"]), f1(r["total"])] for r in tx["rows"]]))
    worst = max(r["total"] for r in tx["rows"] if r["cont"])
    rth = rth_ferrite(E65["ve"])
    w(f"- Largest continuous heat: {worst:.1f} W. With the guaranteed maximum core loss in place of the typical "
      f"figure ({N87_MAX_OVER_TYP} times) the 117 V case becomes "
      f"{tx['rows'][3]['total'] + (N87_MAX_OVER_TYP - 1) * tx['rows'][3]['core']:.1f} W.")
    w(f"- Temperature rise above the air around it: about {worst * rth:.0f} K in still air "
      f"({rth:.1f} K/W), about {worst * rth * FORCED:.0f} K with the fans moving air across it "
      f"({rth * FORCED:.1f} K/W).")
    b130 = 130.0 / (4 * N1 * F_DAB * E65["ae"])
    w(f"- Core flux at the 130 V hardware trip: {b130:.3f} T. The ferrite saturates near {N87_BSAT} T at 100 °C.")
    w(f"- Resistance at 50 kHz including the harmonics of the current: foil {mohm(tx['rows'][0]['r_pri_ac'])} mΩ "
      f"(steady-current value {mohm(tx['r_pri_dc'])} mΩ), litz {mohm(tx['rows'][0]['r_sec_ac'])} mΩ "
      f"(steady-current value {mohm(tx['r_sec_dc'])} mΩ).")
    imag = 117.0 / (4 * tx["lm"] * F_DAB)
    w(f"- Magnetising inductance with a {SHIM * 1e3:.2f} mm spacer in every leg: {tx['lm'] * 1e6:.0f} µH on the "
      f"battery winding ({tx['al'] * 1e9:.0f} nH per turn squared). Magnetising current {imag:.1f} A peak at 117 V, "
      f"{80.0 / (4 * tx['lm'] * F_DAB):.1f} A at 80 V.")
    idc = (N87_BSAT - tx["rows"][3]["b"]) * N1 * E65["ae"] / tx["lm"]
    w(f"- Steady current the battery winding can carry at 117 V before the core nears saturation: {idc:.1f} A. "
      "The blocking capacitors keep the steady current at zero.")
    w(f"- Leakage inductance, estimated: {tx['l_leak'] * 1e6:.1f} µH seen from the rail side. It adds to the "
      "series inductor.")
    w(f"- Wire: foil {tx['len_pri']:.2f} m, litz {tx['len_sec'] * LITZ_LAY:.2f} m, before lead lengths.\n")

    # ---- series inductor ----
    w("## 2. Battery-stage series inductor\n")
    si = series_inductor()
    w(f"Core E 65/32/27 in N87 with the catalogue {SER['gap'] * 1e3:.1f} mm gap in the centre leg "
      f"({SER['al'] * 1e9:.0f} nH per turn squared), {si['n']} turns of the same litz wire in {SER['layers']} layers "
      f"over a {SER['spacer'] * 1e3:.0f} mm spacer.\n")
    w(table(["Case", "Current (A RMS)", "Peak (A)", "Core flux (T peak)", "Core (W)", "Wire (W)",
             "Wire, from the gap's field (W)", "Total (W)"],
            [[r["name"], f1(r["i"]), f1(r["ipk"]), f"{r['b']:.3f}", f1(r["core"]), f1(r["cu"]), f1(r["fringe"]),
              f1(r["total"])] for r in si["rows"]]))
    worst_si = max(r["total"] for r in si["rows"] if r["cont"])
    w(f"- Inductance {si['l'] * 1e6:.1f} µH. With the transformer's leakage the stage has "
      f"{(si['l'] + tx['l_leak']) * 1e6:.1f} µH on the rail side, {(si['l'] + tx['l_leak']) / RATIO ** 2 * 1e6:.2f} µH "
      "seen from the battery side (target 3.0 µH, 53 µH on the rail side).")
    w(f"- Flux at 30 A: {si['b30']:.3f} T at the smallest core section. Saturation near {si['b_sat_i']:.0f} A.")
    w(f"- Wire resistance {mohm(si['r_dc'])} mΩ, length {si['length'] * LITZ_LAY:.2f} m before leads. "
      f"Winding depth {mm(si['build'])} mm of {mm(E65['build'])} mm.")
    w(f"- Largest continuous heat {worst_si:.1f} W: about {worst_si * rth:.0f} K rise in still air, "
      f"{worst_si * rth * FORCED:.0f} K in moving air.\n")
    w("Alternatives on the same core, at the 80 V case:\n")
    alts = []
    for n, al, gap in ((10, 526e-9, 1.5e-3), (12, 360e-9, 2.5e-3), (15, 230e-9, 4.0e-3)):
        a = series_inductor(n, al, gap, layers=2 if n < 15 else 3, spacer=3e-3 if n < 15 else 0.5e-3)
        r = a["rows"][0]
        alts.append([n, f"{gap * 1e3:.1f}", f"{a['l'] * 1e6:.1f}", f"{a['b30']:.3f}", f1(r["core"]), f1(r["cu"]),
                     f1(r["fringe"]), f1(r["total"]), mm(a["build"])])
    w(table(["Turns", "Catalogue gap (mm)", "Inductance (µH)", "Flux at 30 A (T)", "Core (W)", "Wire (W)",
             "Wire, gap field (W)", "Total (W)", "Winding depth (mm)"], alts))

    # ---- boost inductor ----
    w("## 3. Solar boost inductor\n")
    bo = boost()
    c = AMCC[bo["core"]]
    w(f"Amorphous cut core {bo['core']} (section {c['ac'] * 1e6:.0f} mm², {c['mass'] * 1e3:.0f} g), {bo['n']} turns "
      f"of litz wire, {BOOST_WIRE['n']} strands of {BOOST_WIRE['d'] * 1e3:.1f} mm, half on each leg.\n")
    w(table(["Panel voltage (V)", "Rail (V)", "Ripple (A peak to peak)", "Ripple flux (T peak)", "Wire, steady (W)",
             "Wire, ripple (W)", "Wire, gap field (W)", "Core (W)", "Core faces at the gaps (W)", "Total (W)",
             "Rise in still air (K)"],
            [[f"{r['v_in']:.0f}", f"{r['v_rail']:.0f}", f1(r["di"]), f"{r['b_ac']:.3f}", f1(r["dc"]), f1(r["rip"]),
              f1(r["fringe"]), f1(r["core"]), f1(r["gap"]), f1(r["total"]), f"{r['rise']:.0f}"] for r in bo["rows"]]))
    w(f"- Wire resistance {mohm(bo['r_dc'])} mΩ, length {bo['length'] * LITZ_LAY:.1f} m before leads. "
      f"{bo['per_layer']} turns fit in a layer; {bo['layers']} layers are {mm(bo['depth'])} mm deep and the "
      f"coil former has {mm(bo['room'])} mm.")
    w(f"- Gap: {mm(bo['lg'])} mm in total, {mm(bo['lg'] / 2)} mm spacer in each leg (the spreading flux raises "
      f"the inductance {bo['fr']:.2f} times; set the spacer by measurement).")
    w(f"- Flux at {I_BOOST_SAT:.0f} A: {bo['b_sat']:.2f} T. The inductance starts to fall near "
      f"{bo['i_knee']:.0f} A ({AMO_BKNEE} T); the alloy saturates at {AMO_BSAT} T.")
    w(f"- Outside size about {bo['box'][0] * 1e3:.0f} × {bo['box'][1] * 1e3:.0f} × {bo['box'][2] * 1e3:.0f} mm, "
      f"surface {bo['area'] * 1e4:.0f} cm².\n")
    w("Why litz wire. The same inductor wound with one solid 3.0 mm wire, and other cores and turns, at "
      "330 V in and 450 V rail:\n")
    rows = []
    for cn, n, sd in (("AMCC-63", 60, None), ("AMCC-63", 60, 3.0e-3), ("AMCC-50", 60, None), ("AMCC-50", 70, 3.0e-3),
                      ("AMCC-80", 46, None)):
        a = boost(cn, n, solid_d=sd)
        r = a["rows"][2]
        rows.append([cn, n, "solid 3.0 mm" if sd else "litz 100 × 0.3 mm", mohm(a["r_dc"]), f"{a['b_sat']:.2f}",
                     f1(r["dc"] + r["rip"]), f1(r["fringe"]), f1(r["core"]), f1(r["gap"]), f1(r["total"]),
                     "yes" if a["fits"] else "no"])
    w(table(["Core", "Turns", "Wire", "Resistance (mΩ)", "Flux at 28 A (T)", "Wire, own current (W)",
             "Wire, gap field (W)", "Core (W)", "Core faces at gaps (W)", "Total (W)", "Fits the former"], rows))

    # ---- filter inductor ----
    w("## 4. Output filter inductor\n")
    fi = filter_inductor()
    c = AMCC[fi["core"]]
    w(f"Amorphous cut core {fi['core']} (section {c['ac'] * 1e6:.0f} mm², {c['mass'] * 1e3:.0f} g), {fi['n']} turns "
      f"of {FILT_WIRE['w'] * 1e3:.1f} × {FILT_WIRE['t'] * 1e3:.2f} mm flat wire, half on each leg in two layers. "
      f"On each leg the inner layer has {fi['n_in']} turns with {2 * fi['skip'] * 1e3:.0f} mm left clear over the "
      f"gap and the outer layer has {fi['n_out']} turns.\n")
    w(table(["Item", "Value"], [
        ["Wire resistance", f"{mohm(fi['r_dc'])} mΩ ({fi['length']:.1f} m before leads)"],
        ["Heat from the 50 Hz current at 55 A", f"{fi['p50']:.1f} W"],
        ["Ripple, largest in the mains cycle", f"{fi['di_max']:.1f} A peak to peak ({fi['di_rms']:.1f} A RMS over the cycle)"],
        ["Heat from the ripple current in the wire", f"{fi['rip_w']:.1f} W"],
        ["Heat in the wire from the gaps' field", f"{fi['fringe_w']:.1f} W"],
        ["Core", f"{fi['core_w']:.1f} W"],
        ["Core faces at the gaps", f"{fi['gap_w']:.1f} W"],
        ["Total at 55 A", f"{fi['total']:.1f} W"],
        ["Rise in still air, by surface area", f"{fi['rise']:.0f} K"],
        ["Gap", f"{mm(fi['lg'])} mm in total, {mm(fi['lg'] / 2)} mm spacer in each leg (set by measurement)"],
        ["Flux at the rated peak, 78 A", f"{fi['b_rated']:.2f} T"],
        ["Flux at 90 A", f"{fi['b_sat']:.2f} T (inductance starts to fall near {fi['i_knee']:.0f} A)"],
        ["Winding depth", f"{mm(fi['depth'])} mm of {mm(fi['room'])} mm; {mm(fi['window_spare'])} mm left between the two coils"],
        ["Outside size", f"{fi['box'][0] * 1e3:.0f} × {fi['box'][1] * 1e3:.0f} × {fi['box'][2] * 1e3:.0f} mm"],
    ]))
    w("Effect of the clear band and of other choices:\n")
    rows = []
    for cn, n, skip, sp in (("AMCC-125", 44, 6e-3, 1.0e-3), ("AMCC-125", 44, 0.0, 1.0e-3), ("AMCC-125", 44, 0.0, 0.0),
                            ("AMCC-100", 40, 0.0, 0.0)):
        a = filter_inductor(cn, n, skip=skip, spacer=sp)
        rows.append([cn, n, f"{2 * skip * 1e3:.0f}", f"{sp * 1e3:.1f}", mohm(a["r_dc"]), f"{a['b_sat']:.2f}",
                     f1(a["p50"]), f1(a["fringe_w"]), f1(a["core_w"] + a["gap_w"]), f1(a["total"]),
                     "yes" if a["fits"] else "no"])
    w(table(["Core", "Turns", "Clear band (mm)", "Spacer under the wire (mm)", "Resistance (mΩ)", "Flux at 90 A (T)",
             "50 Hz heat (W)", "Wire, gap field (W)", "Core and gap faces (W)", "Total (W)", "Fits the former"], rows))

    # ---- comparison with the temperature study ----
    w("## 5. Against the figures the simulations assumed before these parts were designed\n")
    w("The temperature study and the battery-stage circuit simulation now use the designed figures.\n")
    r80, r117 = tx["rows"][0], tx["rows"][3]
    s80, s117 = si["rows"][0], si["rows"][3]
    b330 = bo["rows"][2]
    w(table(["Quantity", "Assumed before", "As designed"], [
        ["Battery-side winding resistance at 50 kHz", "5 mΩ including capacitor and bars",
         f"{mohm(r80['r_pri_ac'])} mΩ, winding alone"],
        ["Rail-side resistance at 50 kHz", "60 mΩ including capacitor",
         f"{mohm(r80['r_sec_ac'] + si['r_dc'])} mΩ, transformer litz plus inductor"],
        ["Transformer heat at 80 V, 4.3 kW", "24.6 W", f"{r80['total']:.1f} W"],
        ["Transformer heat at 117 V, 4.3 kW", "20.1 W", f"{r117['total']:.1f} W"],
        ["Series inductor heat at 80 V, 4.3 kW", "12.4 W", f"{s80['total']:.1f} W"],
        ["Series inductor heat at 117 V, 4.3 kW", "5.4 W", f"{s117['total']:.1f} W"],
        ["Magnetising inductance", "400 µH", f"{tx['lm'] * 1e6:.0f} µH"],
        ["Boost inductor resistance", "25 mΩ", f"{mohm(bo['r_dc'])} mΩ"],
        ["Boost inductor heat at 18 A, 330 V in", "12.1 W", f"{b330['total']:.1f} W"],
        ["Filter inductor resistance", "9 mΩ", f"{mohm(fi['r_dc'])} mΩ"],
        ["Filter inductor heat at 55 A", "32.2 W", f"{fi['total']:.1f} W"],
    ]))
    # ---- figures handed to sim/thermal/losses.py ----
    cont = [r for r in si["rows"] if r["cont"]]
    xs = np.log([r["ipk"] * RATIO for r in cont]); ys = np.log([r["core"] for r in cont])
    expo, lnk = np.polyfit(xs, ys, 1)
    ref_i = cont[0]["ipk"] * RATIO
    k_core = math.exp(lnk + expo * math.log(ref_i))
    rip = [(r["di"], r["core"] + r["gap"] + r["fringe"] + r["rip"]) for r in bo["rows"]]
    e_b, lnk_b = np.polyfit(np.log([a for a, _ in rip]), np.log([b for _, b in rip]), 1)
    fit = dict(r_tx_pri=r80["r_pri_ac"], r_tx_sec=r80["r_sec_ac"], r_ind=si["r_dc"], ind_core=k_core, ind_ref=ref_i,
               ind_exp=float(expo), ind_fringe=float(np.mean([r["fringe"] for r in cont])),
               boost_r=bo["r_dc"], boost_rip=math.exp(lnk_b + e_b * math.log(5.5)), boost_exp=float(e_b),
               filt_r=fi["r_dc"], filt_rip=fi["core_w"] + fi["gap_w"] + fi["fringe_w"] + fi["rip_w"])
    w("## 6. Figures used by the temperature study\n")
    w("`sim/thermal/losses.py` takes these from the tables above.\n")
    w(table(["Figure", "Value"], [
        ["Transformer battery winding at 50 kHz", f"{mohm(fit['r_tx_pri'])} mΩ"],
        ["Transformer rail winding at 50 kHz", f"{mohm(fit['r_tx_sec'])} mΩ"],
        ["Transformer core", f"section {E65['ae'] * 1e6:.0f} mm², volume {E65['ve'] * 1e6:.2f} cm³"],
        ["Series inductor wire", f"{mohm(fit['r_ind'])} mΩ"],
        ["Series inductor core", f"{fit['ind_core']:.1f} W at {fit['ind_ref']:.0f} A peak on the battery side, "
                                 f"rising with peak current to the power {fit['ind_exp']:.2f}"],
        ["Series inductor wire, from the gap's field", f"{fit['ind_fringe']:.1f} W while the stage runs"],
        ["Boost inductor wire", f"{mohm(fit['boost_r'])} mΩ"],
        ["Boost inductor, heat from the ripple", f"{fit['boost_rip']:.1f} W at 5.5 A peak to peak, rising with "
                                                 f"ripple to the power {fit['boost_exp']:.2f}"],
        ["Filter inductor wire", f"{mohm(fit['filt_r'])} mΩ"],
        ["Filter inductor, heat from the ripple", f"{fit['filt_rip']:.1f} W each while the bridge runs"],
    ]))
    open(os.path.join(HERE, "results.md"), "w").write("\n".join(o))
    return tx, si, bo, fi


# --------------------------------------------------------------------------------------
# Drawings: sections through the windings, to scale
# --------------------------------------------------------------------------------------
def drawings(tx, si, bo, fi):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle, Circle
    ink, ink2 = "#191919", "#666666"
    core_c, former_c, cu_c, litz_c, tape_c, space_c = "#b9bec6", "#e9dfc8", "#d98236", "#3f7fd0", "#f2c94c", "#ffffff"
    out = os.path.join(HERE, "drawings")
    os.makedirs(out, exist_ok=True)

    def start(w, h, title):
        fig, ax = plt.subplots(figsize=(w, h))
        ax.set_aspect("equal"); ax.axis("off")
        ax.set_title(title, fontsize=10, color=ink, loc="left")
        return fig, ax

    def note(ax, xy, text, to):
        ax.annotate(text, xy=xy, xytext=to, fontsize=8, color=ink, va="center",
                    arrowprops=dict(arrowstyle="-", color=ink2, lw=0.6))

    def finish(fig, ax, name, xlim, ylim):
        ax.set_xlim(*xlim); ax.set_ylim(*ylim)
        ax.plot([xlim[0] + 2, xlim[0] + 12], [ylim[0] + 2] * 2, color=ink, lw=1.5)
        ax.text(xlim[0] + 7, ylim[0] + 3, "10 mm", fontsize=7, ha="center", color=ink)
        fig.savefig(os.path.join(out, name), dpi=170, bbox_inches="tight", facecolor="white")
        plt.close(fig)

    def e_window(ax, gap=0.0):
        """One window of the E 65 core with the coil former. Leg axis is vertical. Sizes in mm."""
        wl, ww = 44.4, 12.1
        ax.add_patch(Rectangle((-10, -10.4), 10 + ww + 10.3, wl + 20.8, fc=core_c, ec=ink2, lw=0.6))
        ax.add_patch(Rectangle((0, 0), ww, wl, fc=space_c, ec=ink2, lw=0.6))
        if gap:
            ax.add_patch(Rectangle((-10, wl / 2 - gap / 2), 10, gap, fc=space_c, ec=ink2, lw=0.6))
        ax.add_patch(Rectangle((0.25, 0.2), 1.25, wl - 0.4, fc=former_c, ec=ink2, lw=0.4))
        for y in (0.2, wl - 1.4):
            ax.add_patch(Rectangle((0.25, y), ww - 0.6, 1.2, fc=former_c, ec=ink2, lw=0.4))
        ax.plot([-10, -10], [-10.4, wl + 10.4], color=ink2, lw=0.6, ls=(0, (6, 2, 1, 2)))
        return wl, ww

    # transformer
    fig, ax = start(7.2, 5.6, "Transformer: section through one window of the core")
    wl, ww = e_window(ax)
    x = 1.5; od = LITZ["od"] * 1e3; ft = tx["foil_t"] * 1e3
    for k in range(S1):
        ax.add_patch(Circle((x + od / 2, wl / 2 + (k - (S1 - 1) / 2) * (od + 0.05)), od / 2, fc=litz_c, ec=ink, lw=0.4))
    xs1 = x + od / 2; x += od
    ax.add_patch(Rectangle((x, 1.6), TAPE * 1e3, wl - 3.2, fc=tape_c, ec="none")); x += TAPE * 1e3
    xf = x
    for k in range(N1):
        ax.add_patch(Rectangle((x, (wl - FOIL_W * 1e3) / 2), ft, FOIL_W * 1e3, fc=cu_c, ec=ink, lw=0.3)); x += ft
        ax.add_patch(Rectangle((x, 1.6), FOIL_INS * 1e3, wl - 3.2, fc=tape_c, ec="none")); x += FOIL_INS * 1e3
    ax.add_patch(Rectangle((x, 1.6), TAPE * 1e3, wl - 3.2, fc=tape_c, ec="none")); x += TAPE * 1e3
    for k in range(S2):
        ax.add_patch(Circle((x + od / 2, wl / 2 + (k - (S2 - 1) / 2) * (od + 0.05)), od / 2, fc=litz_c, ec=ink, lw=0.4))
    xs2 = x + od / 2
    note(ax, (xs1, wl / 2 + 4.5 * (od + 0.05)), f"Rail winding, first half:\n{S1} turns of litz wire", (26, 42))
    note(ax, (xf + 0.8, 30), f"Battery winding: {N1} turns of copper foil\n{FOIL_W * 1e3:.0f} × {ft:.2f} mm, tape between turns", (26, 32))
    note(ax, (xs2, 20), f"Rail winding, second half:\n{S2} turns of litz wire", (26, 22))
    note(ax, (0.9, 10), "Coil former", (26, 13))
    note(ax, (-5, 4), "Centre leg (half shown)", (26, 5))
    note(ax, (17, -5), f"Spacer {SHIM * 1e3:.2f} mm between the core halves, every leg", (26, -4))
    ax.plot([-10, 22.4], [wl / 2, wl / 2], color=ink, lw=0.5, ls=":")
    finish(fig, ax, "transformer.png", (-12, 78), (-13, 58))

    # series inductor
    fig, ax = start(7.2, 5.6, "Series inductor: section through one window of the core")
    wl, ww = e_window(ax, gap=SER["gap"] * 1e3)
    sp = SER["spacer"] * 1e3
    ax.add_patch(Rectangle((1.5, 1.6), sp, wl - 3.2, fc="#d9e6d2", ec=ink2, lw=0.4))
    per = SER["n"] // SER["layers"]
    for l in range(SER["layers"]):
        for k in range(per):
            ax.add_patch(Circle((1.5 + sp + od * (l + 0.5) + 0.1 * l, wl / 2 + (k - (per - 1) / 2) * (od + 0.05)), od / 2,
                                fc=litz_c, ec=ink, lw=0.4))
    note(ax, (1.5 + sp + od, wl / 2 + 6), f"{SER['n']} turns of litz wire in {SER['layers']} layers,\ncentred on the gap", (26, 36))
    note(ax, (1.5 + sp / 2, 12), f"Spacer {sp:.0f} mm: keeps the wire away from the gap", (26, 14))
    note(ax, (-5, wl / 2), f"Gap {SER['gap'] * 1e3:.1f} mm in the centre leg only", (26, 24))
    note(ax, (0.9, 6), "Coil former", (26, 5))
    finish(fig, ax, "series-inductor.png", (-12, 78), (-13, 58))

    def c_core(ax, c, lg):
        a, b, cc = c["a"] * 1e3, c["b"] * 1e3, c["c"] * 1e3
        ax.add_patch(Rectangle((0, 0), b + 2 * a, cc + 2 * a, fc=core_c, ec=ink2, lw=0.6))
        ax.add_patch(Rectangle((a, a), b, cc, fc=space_c, ec=ink2, lw=0.6))
        for x0 in (0, a + b):
            ax.add_patch(Rectangle((x0 - 0.2, a + cc / 2 - lg / 2), a + 0.4, lg, fc=space_c, ec=ink2, lw=0.6))
        return a, b, cc

    def former(ax, c, x_leg, a, cc):
        cl, wall, h = c["clear"] * 1e3, c["bob_wall"] * 1e3, c["bob_h"] * 1e3
        y0 = a + (cc - h) / 2 - wall
        fl = (c["room"] * 1e3 + wall)
        for side in (-1, 1):
            xw = x_leg - cl - wall if side < 0 else x_leg + a + cl
            ax.add_patch(Rectangle((xw, y0), wall, h + 2 * wall, fc=former_c, ec=ink2, lw=0.4))
            for y in (y0, y0 + h + wall):
                xf = xw - fl + wall if side < 0 else xw
                ax.add_patch(Rectangle((xf, y), fl, wall, fc=former_c, ec=ink2, lw=0.4))
        return cl + wall

    # boost inductor
    c = AMCC[bo["core"]]
    fig, ax = start(7.6, 6.2, "Solar boost inductor: section through both legs")
    a, b, cc = c_core(ax, c, bo["lg"] / 2 * 1e3)
    od = bo["od"] * 1e3
    per_bob = bo["n"] // 2
    for x_leg in (0, a + b):
        off = former(ax, c, x_leg, a, cc)
        left = per_bob
        for l in range(bo["layers"]):
            t = min(bo["per_layer"], left); left -= t
            for k in range(t):
                y = a + cc / 2 + (k - (t - 1) / 2) * (od + 0.05)
                for side in (-1, 1):
                    xx = x_leg - off - od * (l + 0.5) - 0.1 * l if side < 0 else x_leg + a + off + od * (l + 0.5) + 0.1 * l
                    ax.add_patch(Circle((xx, y), od / 2, fc=litz_c, ec=ink, lw=0.4))
    X = b + 2 * a + 16
    note(ax, (a + b + a + off + od, a + cc / 2 + 20), f"{per_bob} turns of litz wire on each leg,\n{bo['layers']} layers", (X, a + cc - 8))
    note(ax, (a + b + a / 2, a + cc / 2), f"Spacer about {bo['lg'] / 2 * 1e3:.1f} mm in each leg", (X, a + cc / 2))
    note(ax, (a + b + a + c["clear"] * 1e3 + 0.6, a + 12), "Coil former on each leg", (X, a + 14))
    note(ax, (a + b / 2 + 14, a / 2), f"Cut core {bo['core']}", (X, a / 2))
    finish(fig, ax, "boost-inductor.png", (-14, b + 2 * a + 70), (-6, cc + 2 * a + 6))

    # filter inductor
    c = AMCC[fi["core"]]
    fig, ax = start(8.0, 6.8, "Output filter inductor: section through both legs")
    a, b, cc = c_core(ax, c, fi["lg"] / 2 * 1e3)
    wt, ww_ = (FILT_WIRE["t"] + FILT_WIRE["enamel"]) * 1e3, (FILT_WIRE["w"] + FILT_WIRE["enamel"]) * 1e3
    sp = fi["spacer"] * 1e3
    for x_leg in (0, a + b):
        off = former(ax, c, x_leg, a, cc)
        for side in (-1, 1):
            xs = x_leg - off - sp if side < 0 else x_leg + a + off
            ax.add_patch(Rectangle((xs, a + (cc - c["bob_h"] * 1e3) / 2), sp, c["bob_h"] * 1e3, fc="#d9e6d2", ec=ink2, lw=0.3))
            for l, (yy, zs) in enumerate(fi["lay"]):
                for z in zs:
                    xx = x_leg - off - sp - wt * (l + 1) - 0.2 * l if side < 0 else x_leg + a + off + sp + wt * l + 0.2 * l
                    ax.add_patch(Rectangle((xx, a + cc / 2 + z * 1e3 - ww_ / 2), wt, ww_ - 0.1, fc=cu_c, ec=ink, lw=0.4))
    X = b + 2 * a + 20
    note(ax, (a + b + a + off + sp + wt * 1.6, a + cc / 2 + 28), f"Outer layer: {fi['n_out']} turns of flat wire", (X, a + cc - 6))
    note(ax, (a + b + a + off + sp + wt / 2, a + cc / 2 + 18), f"Inner layer: {fi['n_in']} turns in two groups", (X, a + cc - 22))
    note(ax, (a + b + a + off + sp + wt / 2, a + cc / 2), f"{2 * fi['skip'] * 1e3:.0f} mm left clear over the gap,\nfilled with a spacer strip", (X, a + cc / 2 + 4))
    note(ax, (a + b + a / 2, a + cc / 2), f"Spacer about {fi['lg'] / 2 * 1e3:.1f} mm in each leg", (X, a + cc / 2 - 14))
    note(ax, (a + b + a + off + sp / 2, a + 14), f"Spacer {sp:.1f} mm under the wire", (X, a + 12))
    note(ax, (a + b / 2 + 16, a / 2), f"Cut core {fi['core']}", (X, a / 2))
    finish(fig, ax, "filter-inductor.png", (-16, b + 2 * a + 82), (-6, cc + 2 * a + 6))


def self_check():
    """The loss formulas against cases with known answers. Stops the run if one is off."""
    f, h0 = 20e3, 1000.0
    w = 2 * math.pi * f
    # core loss of a sine wave must give back the plain Steinmetz figure
    th = (np.arange(4000) + 0.5) * 2 * math.pi / 4000
    for mat in (N87, AMO):
        assert abs(igse(mat, 0.1 * np.sin(th), f) / (mat["k"] * f ** mat["alpha"] * 0.1 ** mat["beta"]) - 1) < 0.01
    # thin round wire in a field across it: pi w^2 B^2 d^4 / (128 rho)
    d = 0.1e-3
    assert abs(strand_factor(d, f) * h0 ** 2 / (math.pi * w ** 2 * (MU0 * h0) ** 2 * d ** 4 / (128 * rho_cu())) - 1) < 0.01
    # thick round wire: 2 pi a (rho / skin depth) H^2
    d = 12e-3
    assert abs(strand_factor(d, f) * h0 ** 2 / (2 * math.pi * (d / 2) * rho_cu() / skin(f) * h0 ** 2) - 1) < 0.1
    # thin foil carrying a current: its plain resistance
    t, wd, ln = 0.02e-3, 30e-3, 1.0
    assert abs(layer_loss(t, wd, ln, h0, 0.0, f) / (0.5 * (h0 * wd) ** 2 * rho_cu() * ln / (wd * t)) - 1) < 0.01
    # thin foil in a field along both faces: w^2 B^2 t^2 / (24 rho) per volume
    t = 0.1e-3
    assert abs(layer_loss(t, wd, ln, h0, h0, f) / (w ** 2 * (MU0 * h0) ** 2 * t ** 2 / (24 * rho_cu()) * t * wd * ln) - 1) < 0.02
    # battery-stage waveform against the circuit simulation: 60.9 A RMS and 88.7 A peak at 80 V
    wv = dab_wave(80.0, 420.0, 4380.0)
    assert abs(wv["rms"] / 60.9 - 1) < 0.03 and abs(wv["pk"] / 88.7 - 1) < 0.03


if __name__ == "__main__":
    self_check()
    tx, si, bo, fi = report()
    drawings(tx, si, bo, fi)
    print("wrote results.md and drawings/")
