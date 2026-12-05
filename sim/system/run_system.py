#!/usr/bin/env python3
"""Runs every scenario in scenarios.py, writes results.md and one plot per scenario.

    python3 run_system.py            all scenarios, then the random-case sweep
    python3 run_system.py G1 G2      only the named scenarios (no files written except their plots)
"""
import os, sys, time
from multiprocessing import Pool
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scenarios import SC
import montecarlo

HERE = os.path.dirname(os.path.abspath(__file__))
PLOTS = os.path.join(HERE, "plots")
FS = 10000.0     # logging rate, Hz


def longest(mask):
    best = cur = 0
    for m in mask:
        cur = cur + 1 if m else 0
        if cur > best: best = cur
    return best / FS


def sliding_rms(x, n):
    c = np.cumsum(np.insert(x * x, 0, 0.0))
    return np.sqrt((c[n:] - c[:-n]) / n)


def thd(v, t, t0, t1):
    m = (t >= t0) & (t < t1); x = v[m]; n = int(len(x) // 200) * 200; x = x[:n]
    if n < 400: return float("nan")
    X = np.abs(np.fft.rfft(x)) / n; k = n // 200
    return 100 * np.sqrt(np.sum(X[2 * k:41 * k:k] ** 2)) / X[k]


def metrics(s, d, opt):
    t = d["t"]; tv = opt.get("t_valid", 0.15)
    r10 = sliding_rms(d["v_c"], 100); tr = t[50:50 + len(r10)]; ok = tr > tv
    m = dict(vmin=r10[ok].min(), vmax=r10[ok].max(), gap70=longest(r10[ok] < 161.0), low80=float(np.sum(r10[ok] < 184.0)) / FS,
             over110=longest(r10[ok] > 253.0), vpk=np.abs(d["v_c"][t > tv]).max(),
             t650=longest(np.abs(d["v_c"][t > tv]) > 650), t455=longest(np.abs(d["v_c"][t > tv]) > 455), t390=longest(np.abs(d["v_c"][t > tv]) > 390),
             rail_min=d["v_rail"].min(), rail_max=d["v_rail"].max(), il_pk=np.abs(d["i_L"]).max(),
             ib_max=d["i_bat"].max(), ib_min=d["i_bat"].min(), ig_max=sliding_rms(d["i_g"], 2000).max() if len(t) > 2100 else 0.0,
             trip=s.trip, state=s.state, out=list(s.out_closed), e_back=s.e_back, events=list(s.events), hw=s.hw_lim_n)
    if "thd" in opt: m["thd"] = thd(d["v_c"], t, *opt["thd"])
    if "ripple" in opt:
        a, b = opt["ripple"]; x = d["i_bat"][(t >= a) & (t < b)]; n = len(x) // 200 * 200; X = np.abs(np.fft.rfft(x[:n])) / n
        m["ripple100"] = 2 * X[2 * (n // 200)] / np.sqrt(2); m["ib_dc"] = X[0]
    return m


def verdict(m, opt):
    ex = opt.get("expect"); ev = " | ".join(e[1] for e in m["events"]); bad = []
    if ex == "stop":
        return ("As expected", "Stops: nothing left to feed the rail") if m["state"] == "stopped" and not m["trip"] else ("FAIL", "did not stop cleanly")
    if ex == "nobat":
        if m["trip"]: return "Trip", m["trip"]
    elif m["trip"]: bad.append("hardware trip: " + m["trip"])
    if m["state"] == "stopped": bad.append("stopped")
    if m["gap70"] > opt.get("gap_limit", 0.03): bad.append("output below 70%% for %.0f ms" % (m["gap70"] * 1000))
    if m["rail_min"] < 350: bad.append("rail fell to %.0f V" % m["rail_min"])
    if m["t650"] > 0.0002 or m["t455"] > 0.001 or m["t390"] > 0.003: bad.append("output peak %.0f V for too long" % m["vpk"])
    if m["over110"] > 0.5: bad.append("output above 110%% for %.1f s" % m["over110"])
    if "thd" in m and m["thd"] > opt.get("thd_limit", 5.0): bad.append("distortion %.1f%%" % m["thd"])
    if "ilim" in opt and m["ig_max"] > 1.1 * opt["ilim"]: bad.append("grid current %.0f A over its limit" % m["ig_max"])
    lost = [e for e in m["events"] if "grid lost" in e[1]]
    if ex == "shed3" and m["out"] != [True, True, False]: bad.append("expected only output 3 to be shed")
    if ex == "shed2" and m["out"][1]: bad.append("expected output 2 to be shed")
    if ex == "clear" and m["out"] != [True, False, True]: bad.append("expected only output 2 to be opened")
    if ex == "stay" and lost: bad.append("left the grid")
    if ex == "connect" and not any("grid connected" in e[1] for e in m["events"]): bad.append("did not connect")
    if ex == "detect" and not lost: bad.append("grid loss not detected")
    return ("FAIL", "; ".join(bad)) if bad else ("Pass", "")


def plot(name, title, d, m):
    t = d["t"]; r10 = sliding_rms(d["v_c"], 100)
    fig, ax = plt.subplots(4, 1, figsize=(9, 7), sharex=True)
    ax[0].plot(t, d["v_c"], lw=0.5, color="#2563eb", label="output voltage"); ax[0].plot(t[50:50 + len(r10)], r10, color="#dc2626", lw=1.2, label="half-cycle RMS")
    ax[0].axhline(161, color="#888", lw=0.6, ls="--"); ax[0].set_ylabel("V"); ax[0].legend(loc="upper right", fontsize=8)
    ax[1].plot(t, d["i_L"], lw=0.5, color="#2563eb", label="bridge current"); ax[1].plot(t, d["i_g"], lw=0.5, color="#16a34a", label="grid current")
    ax[1].set_ylabel("A"); ax[1].legend(loc="upper right", fontsize=8)
    ax[2].plot(t, d["v_rail"], color="#7c3aed", lw=0.8, label="rail"); ax[2].set_ylabel("V"); ax[2].legend(loc="upper right", fontsize=8)
    ax[3].plot(t, d["p_dab"] / 1000, color="#ea580c", lw=0.8, label="battery power (positive = discharge)")
    ax[3].plot(t, d["p_pv"] / 1000, color="#ca8a04", lw=0.8, label="solar power"); ax[3].set_ylabel("kW"); ax[3].set_xlabel("time (s)"); ax[3].legend(loc="upper right", fontsize=8)
    for a in ax: a.grid(alpha=0.3)
    fig.suptitle(f"{name}: {title}", fontsize=11); fig.tight_layout()
    os.makedirs(PLOTS, exist_ok=True); fig.savefig(os.path.join(PLOTS, name + ".png"), dpi=60); plt.close(fig)


def run_one(name):
    title, group, fn = SC[name]; s, T, ev, opt = fn()
    d = s.run(T, ev); m = metrics(s, d, opt); m["verdict"], m["why"] = verdict(m, opt)
    plot(name, title, d, m)
    return name, m


def main():
    names = sys.argv[1:] or list(SC)
    t0 = time.time()
    with Pool(4) as pool: res = dict(pool.map(run_one, names))
    for n in names:
        m = res[n]
        print(f"{n:4s} {m['verdict']:11s} vmin {m['vmin']:5.0f} gap70 {m['gap70']*1000:5.0f} ms vpk {m['vpk']:4.0f} rail {m['rail_min']:4.0f}-{m['rail_max']:4.0f} "
              f"iL {m['il_pk']:4.0f} ibat {m['ib_min']:5.0f}..{m['ib_max']:4.0f} ig {m['ig_max']:4.1f} "
              + (f"thd {m['thd']:.1f}% " if 'thd' in m else "") + (f"ripple {m['ripple100']:.1f} A of {m['ib_dc']:.0f} " if 'ripple100' in m else "") + m["why"])
        for e in m["events"]: print("       ", e)
    print("wall %.0f s" % (time.time() - t0))
    if sys.argv[1:]: return
    mc, _ = montecarlo.run()
    write(res, mc)


def write(res, mc):
    with open(os.path.join(HERE, "results.md"), "w") as f:
        f.write("# Whole-system simulation results\n\nGenerated by `run_system.py`; do not edit by hand. Plots are in `plots/`.\n\n"
                "\"Lowest voltage\" is the lowest RMS over any 10 ms. \"Time below 70%\" is the longest unbroken time that RMS stays under 161 V; "
                "common equipment rides through about 20 ms, and the measuring window adds up to 10 ms, so 30 ms is used as the limit.\n")
        group = None
        for n, (title, g, fn) in SC.items():
            m = res[n]
            if g != group:
                group = g
                f.write(f"\n## {g}\n\n| Case | Scenario | Lowest voltage (V) | Time below 70% (ms) | Highest peak (V) | Rail lowest to highest (V) | "
                        "Peak bridge current (A) | Battery current, lowest to highest (A) | Result | What happened |\n|---|---|---|---|---|---|---|---|---|---|\n")
            ev = "; ".join("%.2f s %s" % e for e in m["events"]) or "No events"
            extra = []
            if "thd" in m: extra.append("Distortion %.1f%%" % m["thd"])
            if "ripple100" in m: extra.append("100 Hz ripple in the battery %.1f A RMS on %.0f A" % (m["ripple100"], m["ib_dc"]))
            if m["e_back"] > 1: extra.append("%.0f J fed into the dead line before the relays opened" % m["e_back"])
            if m["hw"]: extra.append("hardware current limit acted")
            what = ". ".join(x for x in [m["why"], ev] + extra if x)
            f.write(f"| {n} | {title} | {m['vmin']:.0f} | {m['gap70']*1000:.0f} | {m['vpk']:.0f} | {m['rail_min']:.0f} to {m['rail_max']:.0f} | "
                    f"{m['il_pk']:.0f} | {m['ib_min']:.0f} to {m['ib_max']:.0f} | {m['verdict']} | {what} |\n")
        f.write(mc)


if __name__ == "__main__":
    main()
