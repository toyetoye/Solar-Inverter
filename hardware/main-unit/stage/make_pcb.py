#!/usr/bin/env python3
"""Board layout of one battery power stage: 245 x 115 mm, four copper layers.

Top edge: twelve transistors in a row, tabs flush with the edge for the heatsink.
Left of the isolation strip: battery side. Right of it: rail side (live).
Layer use: top = parts and signals; inner 1 = battery negative / rail negative; inner 2 = battery positive /
rail positive; bottom = the switching nodes and winding paths.

Run:  python3 make_pcb.py
"""
import os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "common"))
import pcblib

W, H = 245.0, 115.0
XB = 155.5                      # centre of the isolation strip
B0, B1 = XB - 4.0, XB + 4.0     # copper-free between these
LV_R, HV_L = B0 - 0.2, B1 + 0.2
ROW = 2.4                       # transistor pad row
STRIP = 12.5                    # bottom of the switching-node strips

L = pcblib.Layout("stage", HERE, W, H, layers=4)


def group(net):
    n = net.lstrip("/")
    if net.startswith("unconnected-") or not n:
        return "N_NONE"
    table = (("B_BATP", r"BAT\+|SN_H[AB]"), ("B_MIDA", r"MID_A|VB_A|HO_A|G[12]|SEN_A|XLV_A|SN_LA"),
             ("B_MIDB", r"MID_B|VB_B|HO_B|G[56]|SN_LB"),
             ("R_RAILP", r"RAIL\+"), ("R_MIDC", r"MID_C|VB_C|OUT_HC|G9|GOFF9|XHV_C"),
             ("R_MIDD", r"MID_D|VB_D|OUT_HD|G11|GOFF11"),
             ("R_LOGIC", r"RGND|\+15V_GD_R|OUT_L[CD]|G1[02]|GOFF1[02]|BS_[CD]"))
    for g, pat in table:
        if re.fullmatch(pat, n):
            return g
    return "B_LOGIC"


L.group_of = group
L.clear_dom = {"B": (1.0, 0.5), "R": (2.5, 1.3)}
L.wide = lambda net: bool(re.fullmatch(r"/?(HO_.|LO_.|G\d+|GOFF\d+|VB_.|BS_.|OUT_..|\+12V_GD|\+15V_GD_R|\+3V3|I_RAW)", net))
L.thermal_refs = {"J1", "J2", "J3", "J4"}
side = lambda ref: {group(n)[0] for n in L.comps[ref]["pins"].values()} - {"N"}

L.outline()
L.strip(B0, 0, B1, H)
for x, y in ((4, 111), (241, 111), (4, 96), (241, 72)):
    L.hole(x, y)

# ---- transistors along the top edge: per leg, the two high-side ones then the two low-side ones -------
LVX = {1: 10, 2: 28, 3: 46, 4: 64, 5: 82, 6: 100, 7: 118, 8: 136}
HVX = {9: 166, 10: 186, 11: 206, 12: 226}
for q, x in {**LVX, **HVX}.items():
    L.put(f"Q{q}", x, ROW, 0, pad=1)

# ---- battery side: large parts -----------------------------------------------------------------------
L.put("U5", 55.55, 19.0, 0, pad=5)                # current sensor at the right-hand end of leg A
L.put("J8", 131.0, 22.0, 0)                       # leg B winding terminal, at the right-hand end of leg B
L.put("J1", 4.7, 18.0, 0, pad=1)                  # ribbon to the control board, left edge
L.put("J3", 5.0, 66.0, 90); L.put("J4", 5.0, 78.0, 90)
for i, c in enumerate((33, 34)):                  # blocking capacitors, left pair: pad 1 (sensor side) on the left
    L.put(f"C{c}", 15.0, 57.0 + 21.0 * i, 0, pad=1)
for i, c in enumerate((35, 36)):                  # right pair, turned round: pad 1 on the right
    L.put(f"C{c}", 75.0, 57.0 + 21.0 * i, 180, pad=1)
L.put("J7", 45.0, 100.0, 0)                       # leg A winding terminal
L.put("C31", 94.5, 34.0, 270, pad=1); L.put("C32", 126.5, 34.0, 270, pad=1)       # film capacitors
L.put("J5", 99.0, 81.5, 0); L.put("J6", 129.0, 81.5, 0)                          # battery terminals
for i, c in enumerate((27, 28, 29, 30)):
    L.put(f"C{c}", 84.3 + 18.6 * i, 100.0, 0)

# ---- rail side: large parts --------------------------------------------------------------------------
UY = {"U3": 22.0, "U4": 46.0}
for u, y in UY.items():
    L.put(u, XB, y, 0)
L.put("C37", 192.0, 43.0, 0, pad=1); L.put("C38", 192.0, 61.5, 0, pad=1)       # rail-side blocking capacitors
L.put("J11", 232.0, 52.0, 0)                      # winding C
L.put("J12", 226.0, 26.0, 0)                      # winding D
L.put("C39", 170.0, 84.0, 0, pad=1)               # film capacitor across the rail
L.put("J9", 214.0, 96.0, 0); L.put("J10", 232.0, 96.0, 0)
L.put("J2", 170.0, 104.0, 0)

# ---- areas kept clear for the copper and the routing --------------------------------------------------
L.block(0, 0, W, 5.0)                             # pad row
L.block(54.0, 12.5, 80.0, 32.0)                    # the sensor and the copper under it
L.block(11.5, 31.5, 79.5, 89)                     # over the sensor-to-capacitor copper and the blocking capacitors

# ---- small parts with a known home -----------------------------------------------------------------
LVS = (1, 5, LV_R, H - 1)
HVS = (HV_L, 5, W - 1, H - 1)
for q, x in LVX.items():
    L.near(f"R{q}", (x + 0.5, 7.8), LVS, rots=(90,))            # gate resistor under the gate pad
    L.near(f"R{8 + q}", (x + 4.2, 8.2), LVS, rots=(90,))        # gate-to-source resistor
L.near("U1", (37.0, 19.5), LVS, rots=(90,)); L.near("U2", (109.0, 19.5), LVS, rots=(90,))
for n, u in ((1, "U1"), (2, "U2")):
    L.near(f"C{n}", f"{u}.8", LVS); L.near(f"D{4 + n}", f"{u}.8", LVS); L.near(f"R{16 + n}", f"D{4 + n}.2", LVS)
    L.near(f"C{4 + n}", f"{u}.1", LVS); L.near(f"C{2 + n}", f"{u}.1", LVS)
    L.near(f"D{2 * n - 1}", f"{u}.7", LVS); L.near(f"D{2 * n}", f"{u}.5", LVS)
for c, x, y in ((42, 14.0, 16.5), (43, 21.0, 16.5), (44, 88.0, 16.5), (45, 142.0, 16.5)):
    L.near(f"C{c}", (x, y), LVS, rots=(0,))
for q, x in HVX.items():
    i = q - 9
    L.near(f"R{27 + i}", (x + 0.5, 7.8), HVS, rots=(90,))
    L.near(f"R{35 + i}", (x + 4.2, 8.2), HVS, rots=(90,))
    L.near(f"D{11 + i}", (x + 7.0, 8.5), HVS, rots=(90,))
    L.near(f"D{7 + i}", (x - 2.5, 9.0), HVS, rots=(90,))
    L.near(f"R{31 + i}", (x - 2.5, 13.5), HVS, rots=(90,))
# each driver: the floating high-side parts beside pins 14-16, the low-side parts beside pins 9-11, 2 mm apart
for n, u in ((1, "U3"), (2, "U4")):
    y = UY[u]
    L.put(f"C{16 + n}", 163.6, y - 3.2, 270); L.put(f"C{10 + n}", 166.4, y - 3.2, 270)
    L.put(f"D{14 + n}", 169.6, y - 3.2, 0, pad=1); L.put(f"R{38 + n}", 176.8, y - 3.2, 180)
    L.put(f"C{14 + n}", 163.6, y + 3.2, 270); L.put(f"C{12 + n}", 166.4, y + 3.2, 270)
    L.near(f"C{18 + n}", f"{u}.3", LVS); L.near(f"R{40 + n}", f"{u}.6", LVS); L.near(f"C{21 + n}", f"{u}.6", LVS)
L.put("C40", 181.5, 21.5, 90); L.put("C41", 214.0, 20.5, 90)
L.near("C21", "U3.3", LVS)
for r in (45, 46, 47):
    L.near(f"R{r}", (114.0, 65.0), LVS, rots=(0,))
L.near("C25", "U5.1", LVS); L.near("R44", "U5.3", LVS); L.near("C26", "J1.14", LVS)
CORR = (11.5, 13.5, 53.0, 31.0)                   # between the transistor row and the sensor copper: both layers free
for r, pin in ((19, 5), (20, 7), (21, 9), (22, 11)):
    L.near(f"R{r}", f"J1.{pin}", CORR)
L.near("R23", "R19.1", CORR); L.near("R24", "R20.1", CORR); L.near("C7", "R23.2", CORR); L.near("C8", "R24.2", CORR)
INS = (138.0, 13.5, LV_R, 60.0)                   # in front of the rail-side drivers' inputs
L.near("R25", "U3.2", INS); L.near("R26", "U3.1", INS); L.near("C9", "R25.2", INS); L.near("C10", "R26.2", INS)

# ---- everything else finds its own place next to what it connects to --------------------------------
L.autoplace(lambda ref: LVS if side(ref) <= {"B"} else HVS,
            weak={"/BGND", "/BAT+", "/+12V_GD", "/+3V3", "/RGND", "/RAIL+", "/+15V_GD_R"})

# ---- copper areas ------------------------------------------------------------------------------------
LVA = (0.6, 0.6, LV_R, H - 0.6); HVA = (HV_L, 0.6, W - 0.6, H - 0.6)
L.zone("/BGND", "In1", LVA); L.zone("/BAT+", "In2", LVA)
L.zone("/RGND", "In1", HVA); L.zone("/RAIL+", "In2", HVA)
# bottom layer, battery side: leg A strip with a tongue to the sensor, sensor to the blocking capacitors
L.zone("/MID_A", "B", [(8.0, 0.6), (78.0, 0.6), (78.0, STRIP), (74.5, STRIP), (74.5, 24.0), (65.6, 24.0), (65.6, STRIP), (8.0, STRIP)])
L.zone("/MID_B", "B", [(80.0, 0.6), (146.5, 0.6), (146.5, STRIP), (137.0, STRIP), (137.0, 29.0), (125.0, 29.0), (125.0, STRIP), (80.0, STRIP)])
L.zone("/SEN_A", "B", [(54.6, 14.5), (64.5, 14.5), (64.5, 32.0), (79.0, 32.0), (79.0, 91.0), (71.5, 91.0), (71.5, 43.0),
                       (19.0, 43.0), (19.0, 91.0), (12.0, 91.0), (12.0, 32.0), (54.6, 32.0)])
L.zone("/SEN_A", "F", [(12.0, 48.0), (19.0, 48.0), (19.0, 91.0), (12.0, 91.0)])
L.zone("/SEN_A", "F", [(71.5, 48.0), (79.0, 48.0), (79.0, 91.0), (71.5, 91.0)])
XA = [(38.5, 49.0), (51.5, 49.0), (51.5, 93.0), (53.5, 93.0), (53.5, 108.0), (36.5, 108.0), (36.5, 93.0), (38.5, 93.0)]
L.zone("/XLV_A", "B", XA); L.zone("/XLV_A", "F", XA)
# bottom layer, rail side
L.zone("/MID_C", "B", [(163.0, 0.6), (199.5, 0.6), (199.5, STRIP), (194.5, STRIP), (194.5, 64.5), (189.5, 64.5), (189.5, STRIP), (163.0, STRIP)])
L.zone("/XHV_C", "B", [(217.0, 39.5), (237.0, 39.5), (237.0, 65.0), (217.0, 65.0)])
L.zone("/MID_D", "B", [(203.0, 0.6), (240.0, 0.6), (240.0, STRIP), (231.5, STRIP), (231.5, 33.0), (220.5, 33.0), (220.5, STRIP), (203.0, STRIP)])

# no vias of other nets under the drain pads of the two high-side rail transistors: they would cut the pads off
# from the positive plane on the inner layer
for q in (9, 11):
    L.novia(HVX[q] + 5.45 - 5.0, 3.5, HVX[q] + 5.45 + 5.0, 14.0)

# ---- labels ------------------------------------------------------------------------------------------
L.text("BATTERY POWER STAGE  rev 0.1", 19.5, 101.0, 1.2)
L.text("BATTERY SIDE  80-130 V", 19.5, 104.5, 1.1)
L.text("RAIL SIDE  520 V  LIVE", 196, 110.5, 1.3)
L.text("ISOLATION", XB, 75, 1.2, rot=90)
for t, x, y in (("BAT+", 99, 74.5), ("BAT-", 129, 74.5), ("WINDING A", 45, 109.5), ("WINDING B", 131, 14.4),
                ("RAIL+", 214, 103.5), ("RAIL-", 232, 103.5), ("WINDING C", 232, 60.0), ("WINDING D", 226, 34.5),
                ("15V", 181, 104), ("TO CONTROL", 5.5, 43.0), ("NTC HS", 5.5, 61.5), ("NTC TX", 5.5, 73.5)):
    L.text(t, x, y, 1.0)

if not L.route(attempts=40, extra_drops={"C42": 2, "C43": 2, "C44": 2, "C45": 2, "C40": 1, "C41": 1}):
    print("NOT ROUTED:", L.failed)
if "--plot" in sys.argv:
    L.plot(os.path.join(HERE, "build", "plot-lv.png"), (0, 0, 80, 48))
    L.plot(os.path.join(HERE, "build", "plot-lv2.png"), (76, 0, 156, 48))
    L.plot(os.path.join(HERE, "build", "plot-hv.png"), (148, 0, 228, 56))
L.finish("Battery side: 1.0 mm between voltage groups (0.5 mm at a surface-mount pad). Rail side: 2.5 mm (1.3 mm). Across the strip: 8 mm.")
L.render(os.path.join(HERE, "build", "top.png"), "top")
L.render(os.path.join(HERE, "build", "bottom.png"), "bottom")
