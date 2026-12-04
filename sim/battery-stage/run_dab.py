#!/usr/bin/env python3
"""Runs the battery-stage simulation over the operating range and writes results.md.

For each case it finds the phase shift that gives the target power, then records
currents and whether each bridge switches with no voltage across it (soft switching).
Needs ngspice on the PATH.
"""
import math, os, re, subprocess, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
FS = 50e3            # switching frequency, Hz
T = 1 / FS
N = 4.2              # turns ratio, rail side : battery side
LS = 3.0e-6          # target series inductance seen from the battery side, H
P_STAGE = 4300       # power one stage must deliver, W
RAIL_MIN, RAIL_MAX = 420.0, 470.0   # limits of the rail voltage, V
TSTOP, TMEAS = 4e-3, 3e-3
K = 175              # switching edge used for the soft-switching check (t = K*T)


def rail_for(v1):
    """Rail voltage rule: turns ratio times battery voltage, within limits."""
    return min(RAIL_MAX, max(RAIL_MIN, N * v1))


def simulate(v1, phi_deg, V2, ls=LS):
    tph = phi_deg / 360 * T
    td5 = tph if tph >= 0 else tph + T
    td6 = td5 + T / 2
    ta = K * T - 30e-9                 # just before the battery bridge turns on
    tc = K * T + tph - 30e-9           # just before the rail bridge turns on
    iavg = formula_power(v1, phi_deg, V2, ls) / v1
    text = open(os.path.join(HERE, "dab.cir.tmpl")).read()
    for key, val in {"V1": v1, "V2": V2, "N": N, "LS": ls, "T": T, "TD5": td5, "TD6": td6, "IAVG": iavg,
                     "TSTOP": TSTOP, "TMEAS": TMEAS, "TA": ta, "TC": tc}.items():
        text = text.replace(f"@{key}@", repr(float(val)))
    with tempfile.NamedTemporaryFile("w", suffix=".cir", delete=False) as f:
        f.write(text); path = f.name
    out = subprocess.run(["ngspice", "-b", path], capture_output=True, text=True).stdout
    os.unlink(path)
    m = {k: float(v) for k, v in re.findall(r"^(\w+)\s*=\s*([-+0-9.eE]+)", out, re.M)}
    need = ["pbp_avg", "irail_avg", "ipri_rms", "ipri_max", "ipri_min", "isec_rms", "icel_rms", "icf_rms",
            "va_before", "vbp_before", "vc_before"]
    if any(k not in m for k in need):
        raise RuntimeError("simulation failed:\n" + out[-2000:])
    m["p_bat"] = m["pbp_avg"]              # power entering the stage from the battery side (negative when charging)
    m["p_rail"] = V2 * m["irail_avg"]      # power arriving at the rail (negative when charging)
    m["ipk"] = max(abs(m["ipri_max"]), abs(m["ipri_min"]))
    m["soft_bat"] = m["va_before"] > 0.9 * m["vbp_before"]
    m["soft_rail"] = m["vc_before"] > 0.9 * V2
    return m


def formula_power(v1, phi_deg, V2, ls=LS):
    """Ideal power for a phase shift, ignoring dead time, losses and the blocking capacitors."""
    phi = math.radians(phi_deg)
    return v1 * (V2 / N) * phi * (math.pi - abs(phi)) / (2 * math.pi ** 2 * FS * ls)


def formula_phi(v1, p, V2, ls=LS):
    """Ideal phase shift in degrees for power p (sign gives direction)."""
    x = abs(p) * 2 * math.pi ** 2 * FS * ls / (v1 * V2 / N)
    disc = math.pi ** 2 - 4 * x
    if disc < 0:
        return math.copysign(90.0, p)
    return math.copysign(math.degrees((math.pi - math.sqrt(disc)) / 2), p)


def solve(v1, p_target, V2, ls=LS):
    """Find the phase shift that delivers p_target at the receiving side."""
    def got(m): return m["p_rail"] if p_target > 0 else m["p_bat"]
    x0 = formula_phi(v1, p_target, V2, ls); m0 = simulate(v1, x0, V2, ls); f0 = got(m0) - p_target
    x1 = x0 * 1.1 + math.copysign(0.3, p_target); m1 = simulate(v1, x1, V2, ls); f1 = got(m1) - p_target
    for _ in range(8):
        if abs(f1) < 0.005 * abs(p_target) or f1 == f0: break
        x2 = x1 - f1 * (x1 - x0) / (f1 - f0)
        x0, f0 = x1, f1
        x1 = x2; m1 = simulate(v1, x1, V2, ls); f1 = got(m1) - p_target
    return x1, m1


HEAD = ("| Battery (V) | Rail (V) | Direction | Power delivered (W) | Phase shift (°) | Battery-side current RMS (A) | "
        "Battery-side peak (A) | Rail-side current RMS (A) | Ripple in each electrolytic (A RMS) | "
        "Ripple in each film capacitor (A RMS) | Loss (W) | Soft switching, battery bridge | Soft switching, rail bridge |\n"
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|\n")


def row(v1, V2, p, phi, m):
    p_in, p_out = (m["p_bat"], m["p_rail"]) if p > 0 else (-m["p_rail"], -m["p_bat"])
    yn = lambda b: "yes" if b else "no"
    return (f"| {v1} | {V2:.0f} | {'discharge' if p > 0 else 'charge'} | {p_out:.0f} | {phi:.1f} | {m['ipri_rms']:.1f} | "
            f"{m['ipk']:.1f} | {m['isec_rms']:.1f} | {m['icel_rms'] / 4:.1f} | {m['icf_rms'] / 2:.1f} | "
            f"{p_in - p_out:.0f} | {yn(m['soft_bat'])} | {yn(m['soft_rail'])} |\n")


def run(cases, f, rail=None, ls=LS):
    for v1, p in cases:
        V2 = rail if rail else rail_for(v1)
        phi, m = solve(v1, p, V2, ls)
        line = row(v1, V2, p, phi, m)
        print(line.strip()); f.write(line)


main_cases = [(80, P_STAGE), (90, P_STAGE), (100, P_STAGE), (110, P_STAGE), (117, P_STAGE),
              (80, 400), (100, 400), (117, 400),
              (90, -P_STAGE), (100, -P_STAGE), (112, -P_STAGE)]

with open(os.path.join(HERE, "results.md"), "w") as f:
    f.write("# Battery stage simulation results\n\n")
    f.write(f"One stage delivering {P_STAGE / 1000:.1f} kW. Turns ratio {N}, series inductance {LS * 1e6:.1f} µH "
            f"(battery side), {FS / 1e3:.0f} kHz. Generated by `run_dab.py`; do not edit by hand.\n\n")
    f.write(f"## Across the battery range\n\nRail = {N} × battery voltage, kept between {RAIL_MIN:.0f} "
            f"and {RAIL_MAX:.0f} V.\n\n" + HEAD)
    run(main_cases, f)

    f.write("\n## Solar holding the rail high with a low battery\n\nRail at 470 V whatever the battery voltage.\n\n" + HEAD)
    run([(80, P_STAGE), (90, P_STAGE), (80, 400), (90, -P_STAGE)], f, rail=470.0)

    f.write("\n## Series inductance 20% off target\n\nBattery at 80 V, rail at 420 V, discharge. "
            "\"Most the stage can deliver\" is the simulated power at a 75° phase shift.\n\n")
    f.write("| Series inductance (µH) | Phase shift for full power (°) | Battery-side current RMS (A) | "
            "Battery-side peak (A) | Loss (W) | Most the stage can deliver (W) |\n|---|---|---|---|---|---|\n")
    for ls in (2.4e-6, 3.0e-6, 3.6e-6):
        phi, m = solve(80, P_STAGE, 420.0, ls)
        top = simulate(80, 75.0, 420.0, ls)
        line = (f"| {ls * 1e6:.1f} | {phi:.1f} | {m['ipri_rms']:.1f} | {m['ipk']:.1f} | "
                f"{m['p_bat'] - m['p_rail']:.0f} | {top['p_rail']:.0f} |\n")
        print(line.strip()); f.write(line)

    f.write("\n## Light load: power against phase shift\n\nBattery at 117 V, rail at 470 V. "
            "Positive power is discharge.\n\n| Phase shift (°) | Power to the rail (W) | Battery-side current RMS (A) |\n|---|---|---|\n")
    for phi in (-6, -4, -3, -2, -1, 0, 1, 2, 3, 4, 6, 8):
        m = simulate(117, float(phi), 470.0)
        line = f"| {phi} | {m['p_rail']:.0f} | {m['ipri_rms']:.1f} |\n"
        print(line.strip()); f.write(line)

    f.write("\nLoss counts transistors, windings, capacitor resistance and the rail connection. Switching and core "
            "losses are not modelled. Battery cable loss is outside the stage and is not counted.\n")
