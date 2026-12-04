"""Temperature and humidity study of the main unit and battery. Writes results.md and plots/.

Run:  python3 run_thermal.py
"""
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import losses as L
import network as N
import mission as M

HERE = os.path.dirname(os.path.abspath(__file__))
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
C1, C2, C3, C4 = "#257de0", "#f47230", "#00b894", "#f2a600"
plt.rcParams.update({"font.size": 9, "axes.edgecolor": INK2, "axes.labelcolor": INK2, "xtick.color": INK2,
                     "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "text.color": INK})


def table(head, rows):
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out) + "\n"


def loss_section():
    u = N.Unit()
    rows = []
    cases = [("12 kW from the battery, battery low (84 V)", N.island_op(12000, 84), 12000),
             ("12 kW from the battery, battery at 100 V", N.island_op(12000, 100), 12000),
             ("12 kW from the battery, battery full (113 V)", N.island_op(12000, 113), 12000),
             ("6 kW from the battery, 100 V", N.island_op(6000, 100), 6000),
             ("3 kW from the battery, 100 V", N.island_op(3000, 100), 3000),
             ("1 kW from the battery, 100 V", N.island_op(1000, 100), 1000),
             ("300 W from the battery, 100 V", N.island_op(300, 100), 300),
             ("Output on with nothing connected", N.island_op(0, 100), 0),
             ("12 kW load in full sun: 9.6 kW solar, rest from the battery", N.island_op(12000, 100, pv=[(4800, 330)] * 2), 12000),
             ("Grid: charging at 10 kW and passing 4.5 kW to loads (63 A)", N.charge_op(10000, 104, 4500), 14500),
             ("Grid: passing 6 kW to loads, battery full", N.charge_op(0, 113, 6000), 6000)]
    for name, op, p in cases:
        T, q = u.steady(op, 40.0)
        z = q["zone"]
        rows.append((name, round(z[0]), round(z[1]), round(z[2]), round(q["mag_air"]), round(q["other"]),
                     round(q["total"]), "%.1f%%" % (100 * p / (p + q["total"])) if p else "-"))
    return table(["Operating point", "Rail-side and solar switches (W)", "Battery-side switches (W)", "Output bridge (W)",
                  "Transformers and inductors (W)", "Everything else (W)", "Total heat (W)", "Efficiency"], rows)


def temp_section():
    rows = []
    for vb, name in ((84, "low (84 V)"), (100, "100 V"), (113, "full (113 V)")):
        for ta in (30, 40, 45, 50):
            T, q = N.Unit().steady(N.island_op(12000, vb), ta)
            m = N.Unit.margins(T)
            worst = min(m, key=m.get)
            rows.append((name, ta, round(q["total"]), round(float(np.max(T["zone"]))),
                         round(max(T["tj_lv"], T["tj_hv"], T["tj_igbt"], T["tj_fw"])), round(T["tx"] + 10),
                         round(T["ind"] + 10), round(T["cap"]), round(T["cap_lv"]),
                         "%s, %d K to spare" % (N.LIMIT_NAMES[worst], m[worst])))
    return table(["Battery", "Room (°C)", "Heat (W)", "Heatsink (°C)", "Hottest junction (°C)", "Transformer hot spot (°C)",
                  "Filter inductor hot spot (°C)", "Rail capacitor core (°C)", "Battery-side capacitor core (°C)",
                  "Closest limit"], rows)


AIR_CASES = [("Clean filter, both fans", dict(flow=1.0), C1),
             ("Filter half blocked or one fan stopped (60% airflow)", dict(flow=0.6), C2),
             ("Filter badly blocked (40% airflow)", dict(flow=0.4), C3),
             ("Both fans stopped", dict(fans=False), C4)]


def derating_section():
    amb = list(range(25, 61, 5))
    rows = []
    fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=110)
    for name, kw, col in AIR_CASES:
        p = []
        why = []
        for ta in amb:
            pm, lim, _ = N.max_power(N.Unit(**kw), ta, 90.0)
            p.append(min(pm, 12000.0) / 1000.0); why.append(lim)
        ax.plot(amb, p, color=col, lw=2, marker="o", ms=4, label=name)
        rows.append([name] + ["%.1f" % v for v in p] + [N.LIMIT_NAMES.get(why[-1], "none")])
    ax.set_xlabel("Room temperature (°C)"); ax.set_ylabel("Continuous power from the battery (kW)")
    ax.set_ylim(0, 13)
    fig.legend(loc="lower center", ncol=2, fontsize=8, frameon=False)
    ax.set_title("Power the unit can hold all day, battery at 90 V", loc="left", fontsize=10)
    fig.tight_layout(rect=(0, 0.1, 1, 1)); fig.savefig(os.path.join(HERE, "plots", "derating.png")); plt.close(fig)
    txt = table(["Cooling condition"] + ["%d °C" % a for a in amb] + ["What limits it at 60 °C"], rows)
    # altitude
    rows = []
    for name, dens in (("Sea level", 1.0), ("Jos, 1,200 m", 0.87)):
        r = [name]
        for ta in (40, 50):
            T, q = N.Unit(density=dens).steady(N.island_op(12000, 90), ta)
            r += [round(float(np.max(T["zone"]))), round(T["tx"] + 10)]
        rows.append(r)
    # pessimistic check
    prow = []
    for label, kw in (("As estimated", {}), ("Losses 40% higher and cooling 30% worse", dict(pess=True))):
        r_ = [label]
        for ta in (35, 40, 45, 50):
            u = N.Unit()
            if kw:
                u.loss_scale = 1.4; u.ha_full *= 0.7; u.r_tx = (2.6, 6.5); u.r_ind = (1.56, 3.9)
            pm, lim, _ = N.max_power(u, ta, 90.0)
            r_.append("%.1f (%s)" % (min(pm, 12000.0) / 1000.0, N.LIMIT_NAMES.get(lim, "no limit reached")))
        prow.append(r_)
    txt += "\nIf the estimates are wrong. Continuous power in kW with a clean filter, and what limits it:\n\n" + table(
        ["Assumption", "35 °C room", "40 °C", "45 °C", "50 °C"], prow)
    txt += "\nAltitude, at 12 kW with a clean filter:\n\n" + table(
        ["Site", "Heatsink at 40 °C room", "Transformer at 40 °C", "Heatsink at 50 °C room", "Transformer at 50 °C"], rows)
    return txt


def fan_stop_section():
    """Full power at 45 C, then both fans stop. How long until something passes its limit?"""
    u = N.Unit()
    op = N.island_op(12000, 90)
    T, _ = u.steady(op, 45.0)
    u.fans = False
    t = 0.0; first = None
    marks = {}
    u.local_air(45.0, u.losses(op, T))          # air inside starts where the fans left it
    u.t_air_nat = T["air"]
    while t < 3600:
        u.step(T, op, 45.0, 2.0); t += 2.0
        m = N.Unit.margins(T)
        for k, v in m.items():
            if v < 0 and k not in marks:
                marks[k] = t
        if len(marks) >= 3:
            break
    order = sorted(marks.items(), key=lambda kv: kv[1])
    return ("Both fans stop at 12 kW in a 45 °C room and the firmware does nothing: "
            + "; ".join("%s passes its limit after %d s" % (N.LIMIT_NAMES[k], v) for k, v in order) + ".\n")


def overload_section():
    rows = []
    cases = [("Dead short held at the current limit for 0.4 s (as first specified)", (64, 5, 0.4)),
             ("Dead short held for 0.1 s", (64, 5, 0.1)),
             ("Two air conditioners starting together: current limit, 160 V, 0.35 s", (90, 160, 0.35)),
             ("Output at 250% for 0.5 s (bridge at its limit, 180 V)", (65, 180, 0.5)),
             ("119% load (62 A) for 5 s at 200 V", (62, 200, 5.0)),
             ("Full load, steady, for comparison", (52.2, 230, 3.0))]
    for name, a in cases:
        s1 = N.overload_event(*a); s2 = N.overload_event(*a, fw_parallel=2)
        rows.append((name, round(s1["fw_igbt"]), round(s1["fw_diode"]), round(s2["fw_diode"]), round(s1["bridge"])))
    return table(["Event, starting from a heatsink at 88 °C", "Freewheel transistor (°C)", "Freewheel diode (°C)",
                  "Freewheel diode if the pair were doubled (°C)", "Bridge transistor (°C)"], rows)


def stage_peak_section():
    rows = []
    for vb in (84, 100):
        a = L.stage_losses(vb, 4300, 110, 110, 100); b = L.stage_losses(vb, 5200, 110, 110, 100)
        rows.append(("%d V" % vb, "%.1f" % (a["lv"] / 8), "%.1f" % (b["lv"] / 8), "%.1f" % (a["hv"] / 4), "%.1f" % (b["hv"] / 4),
                     "+%.0f" % ((b["hv"] - a["hv"]) / 4 * 1.05), round(b["i_rms"]), round(L.dab_wave(vb, L.rail_target(vb), 5200)["i_pk"])))
    return table(["Battery", "Battery-side transistor at 4.3 kW (W each)", "at 5.2 kW (W each)", "Rail-side transistor at 4.3 kW (W each)",
                  "at 5.2 kW (W each)", "Extra junction rise, rail side (K)", "Winding current at 5.2 kW (A RMS)",
                  "Peak current at 5.2 kW (A)"], rows)


def battery_section():
    rows = []
    for room in (30, 40, 45):
        for r_cell, label in ((0.6e-3, "new cells (0.6 mΩ)"), (1.5e-3, "datasheet limit (1.5 mΩ)")):
            t = room + 1.0; soc = 1.0; hours = 0.0; hit = None
            while soc > 0.10:
                ocv = float(np.interp(soc, M.OCV_SOC, M.OCV_V))
                i = 12400.0 / 0.975 / (ocv - 150 * 32 * r_cell)
                t += 10.0 * (i * i * 32 * r_cell - M.G_PACK * (t - room)) / M.C_PACK
                soc -= i * 10.0 / 3600.0 / M.AH; hours += 10.0 / 3600.0
                if t >= 60.0 and hit is None:
                    hit = hours
            rows.append((room, label, "%.1f" % hours, round(t), "no" if hit is None else "after %.1f h" % hit))
    txt = table(["Room (°C)", "Cell resistance", "Hours at 12 kW from full to 10%", "Cell temperature at the end (°C)",
                 "Reaches the 60 °C cell limit"], rows)
    rows = []
    for t in (25, 30, 35, 40, 45):
        cyc = 8000.0 * (3000.0 / 8000.0) ** ((t - 25.0) / 20.0)
        rows.append((t, int(round(cyc, -2)), "%.0f" % (cyc / 365.0)))
    txt += "\nCycle life against average cell temperature, drawn between the two points EVE publishes (8,000 cycles at 25 °C and 3,000 at 45 °C, to 70% capacity):\n\n"
    txt += table(["Average cell temperature (°C)", "Cycles", "Years at one cycle a day"], rows)
    return txt


def mission_section():
    rows = []; hum = []
    for key in M.CLIMATES:
        for label, kw in (("8 h of grid", {}), ("no grid all day", dict(grid_blocks=[]))):
            d = M.run(key, **kw)
            e_load = d["p_served"].sum() * M.DT / 3.6e6; e_loss = d["p_loss"].sum() * M.DT / 3.6e6
            want = d["p_load"].sum() * M.DT / 3.6e6
            rows.append((d["name"], label, "%.0f to %.0f" % (d["t_room"].min(), d["t_room"].max()), round(d["t_sink"].max()),
                         round(d["tj"].max()), round(d["tx"].max()), round(d["t_cell"].max()), "%.0f" % d["t_cell"].mean(),
                         "%.0f of %.0f" % (e_load, want), "%.1f" % e_loss, int(d["over"].sum() * M.DT / 60),
                         "%.0f" % min(d["life_rail_years"], 99), "%d%%" % (100 * (d["flow"] > 0.5 * d["flow"].max()).mean())))
            if label == "8 h of grid":
                hum.append((d["name"], "%.1f to %.1f" % (d["t_dew"].min(), d["t_dew"].max()),
                            "%.0f%%" % d["rh_inv"].max(), "%.0f%%" % d["rh_inv_off"].max(), "%.0f%%" % d["rh_bat"].max(),
                            "%.0f%%" % d["rh_bat_idle"].max(),
                            "%.1f" % ((d["rh_bat_idle"] > 80).sum() * M.DT / 3600.0),
                            "%.1f" % (d["t_cell"] - d["t_dew"]).min()))
                plot_mission(key, d)
                s = M.run(key, stored=True)
                hum[-1] = hum[-1] + ("%.0f%%" % s["rh_inv"].max(), "%.1f" % ((s["rh_inv"] > 80).sum() * M.DT / 3600.0),
                                     "%.1f" % (s["t_cell"] - s["t_dew"]).min())
    t1 = table(["Climate", "Grid", "Room (°C)", "Heatsink peak (°C)", "Junction peak (°C)", "Transformer peak (°C)",
                "Cell peak (°C)", "Cell average (°C)", "Load served (kWh)", "Heat from the unit (kWh)",
                "Minutes over a limit", "Rail capacitor life (years)", "Fans at full speed"], rows)
    t2 = table(["Climate", "Dew point (°C)", "Highest humidity at the inverter boards, unit on",
                "Same, unit switched off", "At the battery boards, battery in use", "Battery idle",
                "Hours a day above 80% at the idle battery", "Smallest gap between cells and dew point (K)",
                "Everything switched off: highest humidity at any board", "Hours a day above 80%",
                "Gap between cells and dew point (K)"], hum)
    return t1, t2


def plot_mission(key, d):
    fig, ax = plt.subplots(3, 1, figsize=(7.6, 7.4), dpi=100, sharex=True)
    h = d["h"]
    ax[0].plot(h, d["tx"], color=C2, lw=1.6, label="transformer hot spot")
    ax[0].plot(h, d["t_sink"], color=C1, lw=1.6, label="heatsink")
    ax[0].plot(h, d["t_cell"], color=C3, lw=1.6, label="battery cells")
    ax[0].plot(h, d["t_room"], color=C4, lw=1.6, label="room")
    ax[0].set_ylabel("°C"); ax[0].legend(loc="upper left", fontsize=8, frameon=False, ncol=2)
    ax[0].set_title(d["name"] + ": one day with 8 hours of grid", loc="left", fontsize=10)
    ax[1].plot(h, d["p_load"] / 1000, color=C1, lw=1.6, label="load")
    ax[1].plot(h, d["p_pv"] / 1000, color=C4, lw=1.6, label="solar used")
    ax[1].plot(h, d["p_bat"] / 1000, color=C2, lw=1.6, label="battery (above zero = discharging)")
    for a, b in M.GRID_BLOCKS:
        ax[1].axvspan(a, b, color="#efefef", lw=0)
    ax[1].text(M.GRID_BLOCKS[0][0] + 0.1, ax[1].get_ylim()[1] * 0.86, "grid on", fontsize=8, color=INK2)
    ax[1].set_ylabel("kW"); ax[1].legend(loc="lower left", fontsize=8, frameon=False, ncol=3)
    ax[2].plot(h, d["rh_bat_idle"], color=C3, lw=1.6, label="at the battery boards, battery idle")
    ax[2].plot(h, d["rh_inv"], color=C1, lw=1.6, label="at the inverter boards, unit on")
    ax[2].axhline(80, color=INK2, lw=0.8, ls="--"); ax[2].text(0.2, 81.5, "80%: damp dust starts to conduct", fontsize=8, color=INK2)
    ax[2].set_ylabel("relative humidity at the surface (%)"); ax[2].set_ylim(0, 105)
    ax[2].set_xlabel("hour of day"); ax[2].set_xlim(0, 24); ax[2].set_xticks(range(0, 25, 3))
    ax[2].legend(loc="lower left" if d["rh_inv"].max() > 50 else "center left", fontsize=8, frameon=False)
    fig.tight_layout(); fig.savefig(os.path.join(HERE, "plots", "day-%s.png" % key)); plt.close(fig)


def condensation_events():
    rows = []
    cases = [("Battery in an air-conditioned room (23 °C). The cooling stops and outside air comes in (30 °C, dew point 25.5 °C)",
              23.0, 30.0, 25.5, [("Battery cells and their boards", M.C_PACK / M.G_PACK), ("Inverter, switched off", 1400.0)]),
             ("Unit delivered from a cooled shop or vehicle (22 °C) into a humid room (30 °C, dew point 26 °C)",
              22.0, 30.0, 26.0, [("Heatsink", 5400.0 / 6.0), ("Transformers", 565.0 * 5.0), ("Battery cells", M.C_PACK / M.G_PACK)]),
             ("Cool Jos night (16 °C), then warm damp morning air (22 °C, dew point 18 °C)",
              17.0, 22.0, 18.0, [("Battery cells and their boards", M.C_PACK / M.G_PACK), ("Inverter, switched off", 1400.0)])]
    for name, tp, ta, td, parts in cases:
        for pname, tau in parts:
            w = M.warm_up_time(tp, ta, td, tau)
            rows.append((name, pname, "none" if w == 0 else ("%.0f min" % (w / 60) if w < 5400 else "%.1f h" % (w / 3600))))
    return table(["Situation", "Part", "Time with water forming on it"], rows)


def cap_life_section():
    rows = []
    for ta in (30, 40, 50):
        T, q = N.Unit().steady(N.island_op(12000, 84), ta)
        T2, q2 = N.Unit().steady(N.island_op(4000, 100), ta)
        f = lambda t: 3000.0 * 2 ** ((105.0 - t) / 10.0) / 8760.0
        rows.append((ta, round(T["cap"]), "%.0f" % min(f(T["cap"]), 99), round(T["cap_lv"]), "%.0f" % min(f(T["cap_lv"]), 99),
                     round(T2["cap"]), "%.0f" % min(f(T2["cap"]), 99)))
    return table(["Room (°C)", "Rail capacitor core at 12 kW (°C)", "Life running like that all the time (years)",
                  "Battery-side capacitor core at 12 kW, 84 V (°C)", "Life (years)", "Rail capacitor core at 4 kW (°C)",
                  "Life (years)"], rows)


def main():
    os.makedirs(os.path.join(HERE, "plots"), exist_ok=True)
    t1, t2 = mission_section()
    out = ["# Temperature and humidity results\n",
           "Generated by `run_thermal.py`; do not edit by hand. Every figure is an estimate from a model of a unit that has not been built.\n",
           "## Where the heat comes from\n", "Room at 40 °C, clean filter.\n", loss_section(),
           "## Temperatures at full power\n", "12 kW from the battery alone, held until everything settles. Clean filter, both fans.\n",
           temp_section(),
           "\nLimits used: junction 125 °C, heatsink 90 °C, transformer 115 °C, filter inductor 120 °C, rail capacitor core 85 °C, battery-side capacitor core 90 °C, air inside 65 °C.\n",
           "## How much power it can hold as the room gets hotter\n", "Continuous power in kW, battery at 90 V.\n", derating_section(),
           "\n![Power against room temperature](plots/derating.png)\n", "\n" + fan_stop_section(),
           "## Short overloads\n", "Hottest points in the output bridge, with the mains cycle resolved. The transistors are rated 175 °C; 150 °C is the working limit used here.\n",
           overload_section(),
           "\nBattery stages at their one-second rating of 5.2 kW:\n", stage_peak_section(),
           "## Capacitor life\n", "Electrolytic capacitors rated 3,000 hours at 105 °C; life doubles for every 10 K cooler.\n", cap_life_section(),
           "## Battery temperature\n", "The pack loses heat slowly: 176 kJ per kelvin of thermal mass and about 11 W per kelvin to the room.\n", battery_section(),
           "## A full day in six climates\n",
           "Heavy household load of 89 kWh with a 12 kW evening peak, two solar strings, a room that the unit itself warms. Grid for 8 hours in three blocks, or not at all.\n",
           t1, "\nPlots for each climate are in `plots/day-*.png`.\n",
           "## Humidity\n",
           "Relative humidity at a surface depends on the surface temperature: a part warmer than the air is drier, a part colder is damper, and at 100% water forms. The same day runs as above.\n",
           t2, "\nEvents that put cold parts in warm damp air:\n", condensation_events()]
    open(os.path.join(HERE, "results.md"), "w").write("\n".join(out))
    print("wrote results.md")


if __name__ == "__main__":
    main()
