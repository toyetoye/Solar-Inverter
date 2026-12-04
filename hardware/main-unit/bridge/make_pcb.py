#!/usr/bin/env python3
"""Board layout of the output bridge board: 200 x 125 mm, four copper layers. All of it is on the rail side (live).

Top edge: the ten transistors, tabs flush with the edge for the heatsink, in the order
S1 S1 S2 S2 | S5 S6 | S3 S3 S4 S4. Layer use: top = parts and signals (and the freewheel link); inner 1 = rail negative;
inner 2 = rail positive; bottom = the two bridge outputs.

Run:  python3 make_pcb.py
"""
import os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "common"))
import pcblib

W, H = 200.0, 125.0
ROW, STRIP = 2.4, 16.0
L = pcblib.Layout("bridge", HERE, W, H, layers=4)


def group(net):
    n = net.lstrip("/")
    if net.startswith("unconnected-") or not n:
        return "N_NONE"
    for g, pat in (("R_RAILP", r"RAIL\+"), ("R_A", r"A|A_OUT|VPA|VNA|OUT_HA|G[12]"), ("R_B", r"B|VPB|VNB|OUT_HB|G[56]"),
                   ("R_FW", r"FW|VPF|VNF|OUT_F[56]|G9|G10")):
        if re.fullmatch(pat, n):
            return g
    return "R_LOGIC"


L.group_of = group
L.clear_dom = {"R": (2.5, 1.3)}
L.wide = lambda net: bool(re.fullmatch(r"/?(OUT_\w+|G\d+|VP.|VN.|\+15V_R|\+3V3)", net))
L.thermal_refs = {"J1", "J2"}
L.outline()
for x, y in ((4, 121), (196, 121), (196, 62), (4, 62), (110, 121)):
    L.hole(x, y)

ALL = (1.0, 5.0, W - 1.0, H - 1.0)
QX = {1: 8, 2: 26, 3: 44, 4: 62, 9: 80, 10: 98, 5: 116, 6: 134, 7: 152, 8: 170}
for q, x in QX.items():
    L.put(f"Q{q}", x, ROW, 0, pad=1)
    dy = 10.5 if q == 10 else 0.0               # S6's gate parts sit below the freewheel link
    L.near(f"R{20 + q}", (x + 0.5, 7.8 + dy), ALL, rots=(90,))
    L.near(f"R{30 + q}", (x + 3.4, 8.3 + dy), ALL, rots=(90,))
    L.near(f"D{q}", (x + 7.6, 9.6 + dy), ALL, rots=(90,))
for q in (1, 2, 5, 6):                           # keep the necks of the positive plane under the high-side collectors open
    L.novia(QX[q] + 5.45 - 5.0, 3.5, QX[q] + 5.45 + 5.0, 17.5)

# ---- drivers and gate supplies -----------------------------------------------------------------------
UPOS = {"U1": (27.0, 29.0), "U3": (93.0, 38.0), "U2": (127.0, 29.0)}
for u, (x, y) in UPOS.items():
    L.put(u, x, y, 90)                          # outputs along the top: pins 16..9 from left to right
L.put("PS1", 3.0, 32.0, 0, pad=1)               # floats on output A; its outputs end beside U1's high-side pins
L.put("PS4", 61.0, 30.0, 0, pad=1)              # low-side supply
L.put("PS3", 80.0, 52.0, 0, pad=1)              # freewheel node
L.put("PS2", 106.0, 44.0, 0, pad=1)             # floats on output B

# ---- output A through the current sensor, output B, rail parts -----------------------------------------
L.put("U5", 36.05, 43.37, 0, pad=5)             # sensor: left pad to the lug, right pad to the bridge
L.put("J7", 29.5, 45.0, 0)
L.put("J8", 146.0, 31.0, 0)
for i, x in enumerate((58.0, 93.0, 128.0, 163.0)):
    L.put(f"C{40 + i}", x, 82.0, 0, pad=1)
for c, x, y in ((44, 69.0, 22.0), (45, 76.0, 22.0), (46, 160.0, 22.0), (47, 168.0, 22.0)):
    L.put(f"C{c}", x, y, 90)
L.put("J3", 70.0, 110.0, 0); L.put("J5", 95.0, 110.0, 0); L.put("J6", 125.0, 110.0, 0); L.put("J4", 150.0, 110.0, 0)
L.put("J1", 4.7, 74.0, 0, pad=1)
L.put("J2", 5.0, 104.0, 90)

# ---- copper areas (declared before the small parts so that they can keep off them) -----------------------
A_ZONE = [(16.9, 0.6), (87.0, 0.6), (87.0, STRIP), (55.5, STRIP), (55.5, 47.5), (45.3, 47.5), (45.3, STRIP), (16.9, STRIP)]
AOUT = (22.5, 39.0, 44.2, 51.0)
B_ZONE = [(102.0, 0.6), (177.5, 0.6), (177.5, STRIP), (152.5, STRIP), (152.5, 37.5), (139.5, 37.5), (139.5, STRIP), (102.0, STRIP)]
FW_ZONE = [(89.3, 0.6), (92.5, 0.6), (92.5, 6.8), (107.3, 6.8), (107.3, 0.6), (110.5, 0.6), (110.5, 13.0), (89.3, 13.0)]
L.block(0, 0, W, 5.0)
L.block(44.5, 16.0, 56.5, 66.5); L.block(21.5, 38.0, 45.0, 52.0)       # output A copper and the sensor
L.block(138.5, 16.0, 153.5, 38.5)                                      # output B copper
L.block(88.5, 5.0, 111.5, 14.0)                                        # freewheel link

# ---- small parts: each floating group in its own patch, 2.5 mm or more from the next ----------------------
REG = {"A": (8.5, 18.5, 25.0, 26.5), "LA": (28.5, 18.5, 44.0, 27.0), "B": (106.0, 18.5, 125.0, 26.5),
       "LB": (128.5, 18.5, 138.0, 27.0), "F": (80.0, 24.0, 106.0, 33.0)}
L.near("C11", "U1.16", REG["A"]); L.near("C12", "U1.16", REG["A"])
L.near("C13", "U1.11", REG["LA"]); L.near("C14", "U1.11", REG["LA"])
L.near("C16", "U2.16", REG["B"]); L.near("C17", "U2.16", REG["B"])
L.near("C18", "U2.11", REG["LB"]); L.near("C19", "U2.11", REG["LB"])
L.near("C21", "U3.16", REG["F"]); L.near("C22", "U3.11", REG["F"])
for n, reg in ((1, (8.5, 37.5, 21.0, 44.0)), (2, (112.0, 49.5, 135.0, 56.0)), (3, (86.0, 57.5, 108.0, 64.0)), (4, (66.0, 35.5, 86.0, 42.0))):
    L.near(f"C{26 + 3 * n - 1}", f"PS{n}.7", reg); L.near(f"C{26 + 3 * n}", f"PS{n}.5", reg)
    L.near(f"C{26 + 3 * n - 2}", f"PS{n}.1", ALL)
LOW = (1.0, 34.0, W - 1.0, 70.0)
for u, c in (("U1", 10), ("U2", 15), ("U3", 20)):
    L.near(f"C{c}", f"{u}.3", LOW)
L.near("R14", "U1.6", LOW); L.near("C25", "U1.6", LOW); L.near("R15", "U2.6", LOW); L.near("C26", "U2.6", LOW)
L.near("C48", "U5.1", (30.0, 66.5, 60.0, 74.0)); L.near("R16", "U5.3", (30.0, 66.5, 60.0, 74.0)); L.near("C49", "R16.2", (30.0, 66.5, 60.0, 74.0))
SIG = (10.5, 54.0, 56.0, 100.0)
for i in range(6):
    L.near(f"R{1 + i}", f"J1.{5 + i}", SIG); L.near(f"R{7 + i}", f"R{1 + i}.1", SIG)
L.near("C8", "J1.1", SIG); L.near("C9", "J1.13", SIG); L.near("R13", "J1.11", SIG); L.near("C7", "R13.2", SIG)
for i, u in enumerate(("U1.1", "U1.2", "U2.1", "U2.2", "U3.1", "U3.2")):
    L.near(f"C{1 + i}", u, LOW)
L.autoplace(lambda ref: LOW, weak={"/RGND", "/RAIL+", "/+15V_R", "/+3V3"})

FULL = (0.6, 0.6, W - 0.6, H - 0.6)
L.zone("/RGND", "In1", FULL); L.zone("/RAIL+", "In2", FULL)
L.zone("/A", "B", A_ZONE); L.zone("/A_OUT", "B", AOUT); L.zone("/B", "B", B_ZONE); L.zone("/FW", "F", FW_ZONE)

# ---- labels ------------------------------------------------------------------------------------------
L.text("OUTPUT BRIDGE BOARD  rev 0.1", 150.0, 62.0, 1.5)
L.text("ALL OF THIS BOARD IS LIVE: UP TO 520 V", 150.0, 66.0, 1.2)
for t, x, y in (("OUT A (L)", 29.5, 53.5), ("OUT B (N)", 146.0, 40.5), ("RAIL+", 70.0, 118.0), ("RAIL-", 95.0, 118.0),
                ("RAIL-", 125.0, 118.0), ("RAIL+", 150.0, 118.0), ("TO CONTROL", 6.6, 67.3), ("NTC", 12.0, 104.0)):
    L.text(t, x, y, 1.0)

if not L.route(attempts=int(os.environ.get("PASSES", "30")), extra_drops={f"C{c}": 2 for c in (44, 45, 46, 47)}, seed=int(os.environ.get("SEED", "2"))):
    print("NOT ROUTED:", L.failed)
if "--plot" in sys.argv:
    L.plot(os.path.join(HERE, "build", "plot-a.png"), (0, 0, 100, 70), scale=12)
    L.plot(os.path.join(HERE, "build", "plot-b.png"), (95, 0, 200, 70), scale=12)
L.finish("Everything here is on the rail side: 2.5 mm between voltage groups (1.3 mm at a surface-mount pad).")
L.render(os.path.join(HERE, "build", "top.png"), "top")
L.render(os.path.join(HERE, "build", "bottom.png"), "bottom")
