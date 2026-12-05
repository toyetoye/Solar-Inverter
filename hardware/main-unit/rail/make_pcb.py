#!/usr/bin/env python3
"""Board layout of the rail and solar board: 262 x 190 mm, four copper layers. All of it is on the rail side (live).

Top edge, left: the six solar power devices, tabs flush with the edge for the heatsink. Left part: the two boost stages
side by side, then the control connector, bleed switch, balancing resistors and the rail lugs. Right part: the sixteen
rail capacitors. Layer use: top = parts and signals; inner 1 = rail negative; inner 2 = rail positive; bottom = the
solar and switching nodes and the capacitor midpoint.

Run:  python3 make_pcb.py
"""
import os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "common"))
import pcblib

W, H = 262.0, 190.0
ROW, STRIP = 2.4, 12.5
L = pcblib.Layout("rail", HERE, W, H, layers=4)


def group(net):
    n = net.lstrip("/")
    if net.startswith("unconnected-") or not n:
        return "N_NONE"
    for g, pat in (("R_RAILP", r"RAIL\+"), ("R_MID", r"RAIL_MID"), ("R_PV1", r"PV1P"), ("R_PV2", r"PV2P"),
                   ("R_SW1", r"SW1"), ("R_SW2", r"SW2"), ("R_BLD", r"BLD")):
        if re.fullmatch(pat, n):
            return g
    if re.fullmatch(r"(VR|VM|VP1|VP2)_\d|BAL[HL]\d", n):
        return "R_" + n                       # each node of a resistor chain is at its own voltage
    return "R_LOGIC"


L.group_of = group
L.clear_dom = {"R": (2.5, 1.3)}
L.wide = lambda net: bool(re.fullmatch(r"/?(GD\d|G\d|G_BL|\+15V_R|BLD|\+3V3)", net))
L.thermal_refs = {"J1", "J2"}
L.outline()
for x, y in ((4, 172), (258, 184), (258, 6), (116, 6), (102, 184)):
    L.hole(x, y)

LEFT = (1.0, 5.0, 107.0, H - 1)
X0 = {1: 0.0, 2: 54.0}
# ---- the two solar stages ---------------------------------------------------------------------------
for k, x0 in X0.items():
    r, c, j = 40 + 11 * (k - 1), 30 + 7 * (k - 1), 13 + 4 * (k - 1)
    L.put(f"Q{k}", x0 + 6.0, ROW, 0, pad=1)                    # boost switch
    L.put(f"D{2 * k - 1}", x0 + 24.0, ROW, 0, pad=1)           # boost diode
    L.put(f"D{2 * k}", x0 + 42.0, ROW, 0, pad=1)               # bypass diode
    L.put(f"J{j}", x0 + 46.5, 20.0, 0); L.put(f"J{j + 1}", x0 + 46.5, 32.0, 0)       # panel +, inductor feed
    L.put(f"J{j + 2}", x0 + 23.0, 21.5, 0)                     # inductor return (switching node)
    L.put(f"J{j + 3}", x0 + 12.0, 86.0, 0)                     # panel -
    L.put(f"C{c}", x0 + 46.5, 50.0, 180, pad=1); L.put(f"C{c + 1}", x0 + 46.5, 71.0, 180, pad=1)   # input capacitors
    L.put(f"RV{k}", x0 + 46.5, 88.0, 180, pad=1)
    L.put(f"R{r + 2}", x0 + 12.0, 38.2, 270)                   # current-measuring resistor, across the edge of the PV- copper
    L.put(f"C{c + 3}", x0 + 33.5, 19.5, 90)
    for i in range(5):                                          # voltage-measuring chain, high end on the right
        L.put(f"R{r + 4 + i}", x0 + 46.0 - 6.5 * i, 98.5, 180)
    L.put(f"C{c + 2}", x0 + 18.0, 118.0, 0, pad=1)             # film capacitor across the rail
    L.novia(x0 + 29.45 - 5.0, 3.5, x0 + 29.45 + 5.0, 14.0); L.novia(x0 + 47.45 - 5.0, 3.5, x0 + 47.45 + 5.0, 14.0)
    L.block(x0 + 5.5, 39.5, x0 + 54.0, 94.0)                   # the solar copper: no small parts on it
    L.block(x0 + 17.0, 12.5, x0 + 29.0, 28.5)
    L.near(f"R{r}", (x0 + 6.5, 7.8), LEFT, rots=(90,)); L.near(f"R{r + 1}", (x0 + 2.6, 8.5), LEFT, rots=(90,))
    L.near(f"D{5 + k}", (x0 + 2.6, 14.0), LEFT, rots=(90,))
    L.near(f"U{2 + k}", (x0 + 11.0, 30.0), LEFT, rots=(0, 180)); L.near(f"C{c + 4}", f"U{2 + k}.6", LEFT)
    L.near(f"R{r + 3}", f"U{2 + k}.1", LEFT); L.near(f"C{c + 5}", f"R{r + 3}.2", LEFT)
    L.near(f"R{r + 9}", (x0 + 14.5, 98.5), LEFT, rots=(0, 180)); L.near(f"C{c + 6}", f"R{r + 9}.1", LEFT)
    L.near(f"R{r + 10}", f"R{r + 9}.1", LEFT)

# ---- control connector, gate driver, bleed -------------------------------------------------------------
L.put("J1", 4.7, 110.0, 0, pad=1)
L.put("J2", 5.0, 150.0, 90)
L.near("U1", (10.0, 21.0), LEFT, rots=(90,)); L.near("C6", "U1.6", LEFT); L.near("C7", "U1.6", LEFT)
L.near("R1", "U1.2", LEFT); L.near("R2", "U1.4", LEFT); L.near("R3", "U1.1", LEFT)
L.put("Q3", 30.0, 146.0, 0)
L.near("U2", (16.0, 147.0), LEFT, rots=(0,)); L.near("C5", "U2.6", LEFT); L.near("R37", "U2.1", LEFT); L.near("R4", "U2.2", LEFT)
L.near("R38", "U2.7", LEFT); L.near("R39", "Q3.1", LEFT); L.near("D5", "Q3.1", LEFT)
L.put("J12", 46.0, 146.0, 0); L.put("J11", 59.0, 146.0, 0)
L.near("C1", "J1.1", LEFT); L.near("C2", "J1.17", LEFT)

# ---- balancing resistors and the rail measuring chains ------------------------------------------------
for i in range(3):
    x = 70.0 + 6.0 * i
    L.put(f"R{11 + 2 * i}", x, 139.5, 270); L.put(f"R{12 + 2 * i}", x, 146.2, 270)       # rail + (top) to midpoint (bottom)
    x = 88.0 + 6.0 * i
    L.put(f"R{18 + 2 * i}", x, 139.5, 90); L.put(f"R{17 + 2 * i}", x, 146.2, 90)         # rail - (top) to midpoint (bottom)
for i in range(5):
    L.put(f"R{23 + i}", 101.0 - 6.5 * i, 131.0, 180)         # rail voltage
    L.put(f"R{30 + i}", 101.0 - 6.5 * i, 153.0, 180)         # midpoint voltage
L.near("R28", (68.5, 131.0), LEFT, rots=(0, 180)); L.near("C3", "R28.1", LEFT); L.near("R29", "R28.1", LEFT)
L.near("R35", (68.5, 153.0), LEFT, rots=(0, 180)); L.near("C4", "R35.1", LEFT); L.near("R36", "R35.1", LEFT)

# ---- rail lugs and the capacitor bank --------------------------------------------------------------------
for i in range(4):
    L.put(f"J{3 + i}", 16.0 + 24.0 * i, 164.0, 0); L.put(f"J{7 + i}", 16.0 + 24.0 * i, 181.0, 0)
CX = (127.0, 165.0, 203.0, 241.0); CY = (45.0, 83.0, 121.0, 159.0)
for i in range(8):                                             # rows 1 and 2: rail + to midpoint
    L.put(f"C{11 + i}", CX[i % 4] - 5.0, CY[i // 4], 0, pad=1)
for i in range(8):                                             # rows 3 and 4: midpoint to rail -
    L.put(f"C{19 + i}", CX[i % 4] - 5.0, CY[2 + i // 4], 0, pad=1)
L.block(0, 0, W, 5.0)
L.block(8.5, 157.5, 96.0, 188.5)
L.block(65.0, 135.0, 108.0, 151.0)
L.autoplace(lambda ref: LEFT, weak={"/RGND", "/RAIL+", "/+15V_R", "/+3V3"})

# ---- copper areas ------------------------------------------------------------------------------------
FULL = (0.6, 0.6, W - 0.6, H - 0.6)
L.zone("/RGND", "In1", FULL); L.zone("/RAIL+", "In2", FULL)
for k, x0 in X0.items():
    sw = [(x0 + 9.5, 0.6), (x0 + 36.9, 0.6), (x0 + 36.9, STRIP), (x0 + 28.5, STRIP), (x0 + 28.5, 28.0), (x0 + 17.5, 28.0),
          (x0 + 17.5, STRIP), (x0 + 9.5, STRIP)]
    L.zone(f"/SW{k}", "B", sw)
    L.zone(f"/PV{k}P", "B", (x0 + 39.6, 0.6, x0 + 53.2, 93.0))
    pvn = [(x0 + 6.0, 40.0), (x0 + 22.5, 40.0), (x0 + 22.5, 80.5), (x0 + 37.0, 80.5), (x0 + 37.0, 93.0), (x0 + 6.0, 93.0)]
    L.zone(f"/PV{k}N", "F", pvn); L.zone(f"/PV{k}N", "B", pvn)
L.zone("/RAIL_MID", "B", [(108.5, 26.5), (261.4, 26.5), (261.4, 178.0), (108.5, 178.0), (108.5, 150.0), (66.0, 150.0),
                         (66.0, 145.5), (108.5, 145.5)])
for lay in ("F", "B"):
    L.zone("/RAIL+", lay, (9.0, 158.0, 95.5, 170.0)); L.zone("/RGND", lay, (9.0, 174.5, 95.5, 187.6))

# ---- labels ------------------------------------------------------------------------------------------
L.text("RAIL AND SOLAR BOARD  rev 0.1", 185.0, 8.0, 1.6)
L.text("ALL OF THIS BOARD IS LIVE: UP TO 520 V.  MEASURE THE RAIL BEFORE TOUCHING", 185.0, 13.0, 1.3)
for k, x0 in X0.items():
    for t, x, y in ((f"PV{k}+", x0 + 37.5, 20.0), (f"L{k} IN", x0 + 37.5, 32.0), (f"L{k} OUT", x0 + 23.0, 30.0), (f"PV{k}-", x0 + 12.0, 79.5)):
        L.text(t, x, y, 1.0)
for i in range(4):
    L.text("RAIL+", 28.0 + 24.0 * i, 164.0, 1.0, rot=90); L.text("RAIL-", 28.0 + 24.0 * i, 181.0, 1.0, rot=90)
for t, x, y in (("BLEED R", 52.5, 138.5), ("TO CONTROL", 16.0, 106.5), ("NTC", 12.0, 150.0)):
    L.text(t, x, y, 1.0)

drops = {f"R{42 + 11 * (k - 1)}": 11 for k in (1, 2)}
drops.update({f"C{33 + 7 * (k - 1)}": 2 for k in (1, 2)})
if not L.route(attempts=int(os.environ.get("PASSES", "30")), extra_drops=drops):
    print("NOT ROUTED:", L.failed)
if "--plot" in sys.argv:
    L.plot(os.path.join(HERE, "build", "plot-a.png"), (0, 0, 110, 60), scale=11)
    L.plot(os.path.join(HERE, "build", "plot-b.png"), (0, 90, 110, 190), scale=11)
L.finish("Everything here is on the rail side: 2.5 mm between voltage groups (1.3 mm at a surface-mount pad).")
L.render(os.path.join(HERE, "build", "top.png"), "top")
L.render(os.path.join(HERE, "build", "bottom.png"), "bottom")
