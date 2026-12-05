#!/usr/bin/env python3
"""Board layout of the AC board: 240 x 172 mm, four copper layers.

Upper part (y < 114): the mains copper. It lies on the bottom layer and on inner layer 2, the same shape on both.
The top layer above it carries only the thin signal tracks of the sensors and relay coils.
Lower part: measuring, relay drivers and the connector to the control board, over a rail-negative plane (inner 1)
and a 3.3 V plane (inner 2). Bottom-left corner: the earth terminal, behind an 8 mm copper-free barrier.

Run:  python3 make_pcb.py
"""
import os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "common"))
import pcblib

W, H = 240.0, 172.0
L = pcblib.Layout("ac", HERE, W, H, layers=4)

LIVE = r"BUS_L|LA|GL|SH_INP|SH_INN|SH_HIN|SH_HLDO"


def group(net):
    n = net.lstrip("/")
    if net.startswith("unconnected-") or not n:
        return "N_NONE"
    if n == "PE":
        return "E_PE"
    if re.fullmatch(LIVE, n):
        return "R_L"
    m = re.fullmatch(r"O([123])R?", n)
    if m:
        return "R_O" + m.group(1)
    if re.fullmatch(r"BUS_N|DAMP|GS_L|GS_N|MID_L|MID_N|RAILS|ISO_A1|ISO_M1|ISO_B1|ISO_B2|V[BMG]_[LN]\d", n):
        return "R_" + n
    return "R_LOGIC"


L.group_of = group
L.clear_dom = {"R": (2.5, 1.3)}
L.wide = lambda net: bool(re.fullmatch(r"/?(V_COIL|K\w+_C|\+3V3)", net))
L.thermal_refs = {"J1", "J2", "J3", "J4", "J5", "J6"}
L.outline()
for x, y in ((4, 4), (4, 60), (4, 166), (146, 8), (236, 4), (140, 167), (236, 168)):
    L.hole(x, y)
L.strip(22.0, 137.0, 30.0, H); L.strip(0.0, 129.0, 30.0, 137.0)       # barrier round the earth corner

ZB = []                                          # mains copper: (net, corner list), drawn on the bottom and inner 2
# ---- the three outputs ------------------------------------------------------------------------------
XA = {1: 6.0, 2: 50.0, 3: 94.0}
YA, YP, YS = 48.8, 23.0, 44.4                    # relay coil pin, row of heavy pads, sensor signal pins
for k, xa in XA.items():
    L.put(f"K{k}", xa, YA, 90, pad="A1")        # coil pins on the left, contacts on the right: bus below, output above
    L.put(f"U{k}", xa + 23.5, YS, 0, pad=1)     # heavy pads at the top, signal pins at the bottom
    L.put(f"J{16 + k}", xa + 30.4, 10.0, 0)
    L.put(f"C{13 + k}", xa + 24.45, YS + 3.2, 0)
    ZB.append((f"/O{k}R", [(xa + 8.5, 18.0), (xa + 25.2, 18.0), (xa + 25.2, 28.0), (xa + 8.5, 28.0)]))
    ZB.append((f"/O{k}", [(xa + 25.6, 4.0), (xa + 36.2, 4.0), (xa + 36.2, 28.0), (xa + 25.6, 28.0)]))

# ---- grid input and bridge input -----------------------------------------------------------------------
L.put("U4", 163.0, YS, 0, pad=1); L.put("J11", 170.0, 10.0, 0); L.put("C20", 163.95, YS + 3.2, 0)
ZB.append(("/GL", [(165.0, 4.0), (176.0, 4.0), (176.0, 28.0), (165.0, 28.0)]))
L.put("J10", 196.0, 10.0, 0)
L.put("R60", 191.5, 26.0, 270); L.put("R61", 200.5, 26.0, 270)        # the shunt: inductor side up
L.put("R62", 206.6, 22.6, 0); L.put("R63", 206.6, 29.4, 0)
L.put("U5", 219.0, 31.0, 0)
HS, LS = (204.0, 16.0, 214.6, 50.0), (223.4, 16.0, 235.0, 50.0)
L.near("C5", "U5.6", HS); L.near("C6", "U5.1", HS); L.near("C7", "U5.1", HS); L.near("C8", "U5.5", HS); L.near("C9", "U5.5", HS)
L.near("C10", "U5.13", LS); L.near("C11", "U5.16", LS); L.near("C12", "U5.12", LS); L.near("C13", "U5.12", LS); L.near("R64", "U5.14", LS)
L.put("J12", 196.0, 41.0, 0)                    # ties the top-layer shunt copper to the bus on the other layers
L.put("RV1", 181.0, 68.0, 270, pad=1)
for j, x in (("J13", 178.0), ("J14", 193.0), ("J15", 208.0), ("J16", 223.0)):
    L.put(j, x, 92.0, 0)

# ---- filter and damping capacitors ----------------------------------------------------------------------
for c, x in ((42, 17.0), (43, 43.0), (44, 69.0), (45, 95.0), (40, 129.0), (41, 155.0)):
    L.put(f"C{c}", x, 69.0, 270, pad=1)
L.put("J20", 13.0, 121.0, 0)
BUSL = [(9.0, 54.0)]
for xa in XA.values():
    BUSL += [(xa + 8.0, 54.0), (xa + 8.0, 48.0), (xa + 17.0, 48.0), (xa + 17.0, 54.0)]
BUSL += [(137.0, 54.0), (137.0, 18.0), (164.6, 18.0), (164.6, 28.0), (159.4, 28.0), (159.4, 54.0), (186.0, 54.0), (186.0, 27.6), (206.0, 27.6),
         (206.0, 72.0), (157.0, 72.0), (157.0, 84.0), (9.0, 84.0)]      # 30 mm wide where it carries the whole load
ZB.append(("/BUS_L", BUSL))
ZB.append(("/DAMP", [(9.0, 100.0), (106.5, 100.0), (106.5, 113.0), (19.0, 113.0), (19.0, 126.5), (7.0, 126.5), (7.0, 113.0), (9.0, 113.0)]))
ZB.append(("/BUS_N", [(109.5, 100.0), (160.0, 100.0), (160.0, 76.5), (229.5, 76.5), (229.5, 113.0), (109.5, 113.0)]))

# ---- voltage measuring -------------------------------------------------------------------------------
for i in range(6):
    L.put(f"R{101 + i}", 112.0, 75.5 + 5.2 * i, 270)                  # bus live: down the gap between the capacitors
    L.put(f"R{107 + i}", 160.0 - 5.2 * i, 119.0, 180)                 # bus neutral: along the edge of the neutral copper
for n, (j, x) in enumerate((("J21", 76.0), ("J22", 92.0), ("J23", 108.0), ("J24", 124.0))):
    L.put(j, x, 163.0, 0)
    for i in range(6):
        L.put(f"R{113 + 6 * n + i}", x, 154.5 - 5.2 * i, 90)
L.put("U7", 124.0, 123.5, 0); L.put("U6", 100.0, 122.0, 0)

# ---- earth corner and insulation test ---------------------------------------------------------------------
L.put("J26", 9.0, 152.0, 0)
L.put("R71", 18.4, 159.0, 180, pad=2); L.put("R70", 38.5, 159.0, 180, pad=2); L.put("J25", 64.5, 160.0, 0)
L.put("R72", 18.4, 152.0, 0, pad=1); L.put("R73", 38.5, 152.0, 0, pad=1)
L.put("R74", 18.4, 145.0, 0, pad=1); L.put("R75", 38.5, 145.0, 0, pad=1)
L.near("Q11", "R75.2", (56.5, 130.0, 71.0, 147.0))
VPE = (56.5, 148.6, 70.0, 153.6)
for r in ("R76", "C31", "D9", "R77"):
    L.near(r, "R73.2", VPE)

# ---- connectors -------------------------------------------------------------------------------------
L.put("J1", 191.0, 159.5, 270, pad=1)           # pin 1 at the right; the ribbon leaves over the bottom edge
L.put("J3", 204.0, 164.0, 0, pad=1); L.put("J2", 224.0, 164.0, 0, pad=1)
L.put("J4", 228.0, 123.0, 90, pad=1); L.put("J5", 228.0, 134.0, 90, pad=1); L.put("J6", 228.0, 145.0, 90, pad=1)

L.block(0, 0, W, 116.0)                          # nothing else goes among the mains copper
L.block(0, 127.0, 32.0, H)                       # nor in the earth corner
SIG = (33.0, 117.5, 226.0, 156.0)
DRV = (150.0, 122.0, 224.0, 153.0)
L.near("C3", "J2.1", (205.0, 150.0, 236.0, 160.0)); L.near("C4", "J2.1", DRV)
CMD = ["K1", "K2", "K3", "KGA", "KGB", "KNE", "KPRE"]
for i in range(7):
    L.near(f"Q{1 + i}", f"J1.{5 + i}", DRV); L.near(f"D{1 + i}", f"Q{1 + i}.3", DRV)
    L.near(f"R{11 + i}", f"Q{1 + i}.1", DRV); L.near(f"R{1 + i}", f"R{11 + i}.1", DRV)
L.near("Q8", "Q6.1", DRV); L.near("D8", "Q8.1", DRV); L.near("R18", "Q8.1", DRV); L.near("C32", "Q8.1", DRV)
L.near("R9", "J4.1", DRV); L.near("C33", "J4.1", DRV)
ISO = (40.0, 118.0, 74.0, 129.0)
for r in ("Q10", "R20", "Q9", "R19", "R8"):
    L.near(r, "Q11.1", ISO)
AMP = (80.0, 116.5, 150.0, 127.5)
L.near("C23", "U6.8", AMP); L.near("C24", "U7.8", AMP)
for i, u in enumerate(("U7", "U6", "U6")):
    p, m, o = (("3", "2", "1"), ("3", "2", "1"), ("5", "6", "7"))[i]
    L.near(f"R{137 + 2 * i}", f"{u}.{p}", AMP); L.near(f"C{25 + 2 * i}", f"{u}.{p}", AMP)
    L.near(f"R{138 + 2 * i}", f"{u}.{m}", AMP); L.near(f"C{26 + 2 * i}", f"{u}.{m}", AMP)
    L.near(f"R{143 + i}", f"{u}.{o}", AMP)
L.near("R90", "U7.5", AMP); L.near("R91", "U7.5", AMP); L.near("C22", "U7.5", AMP)
L.near("C1", "J1.1", DRV); L.near("C2", "J1.2", DRV)
for k, pin in ((1, 17), (2, 19), (3, 21), (4, 23)):
    L.near(f"R{20 + k}", f"J1.{pin}", DRV); L.near("C21" if k == 4 else f"C{16 + k}", f"R{20 + k}.2", DRV)
L.autoplace(lambda ref: DRV, weak={"/RGND", "/+3V3", "/V_COIL"})

# ---- copper areas ------------------------------------------------------------------------------------
for net, pts in ZB:
    L.zone(net, "B", pts); L.zone(net, "In2", pts)
L.zone("/LA", "F", (186.0, 4.0, 203.0, 24.4)); L.zone("/BUS_L", "F", (186.0, 27.6, 203.0, 47.5))
L.zone("/RGND", "In1", [(0.6, 0.6), (178.0, 0.6), (178.0, 76.0), (219.0, 76.0), (219.0, 0.6), (W - 0.6, 0.6), (W - 0.6, H - 0.6),
                        (30.5, H - 0.6), (30.5, 128.5), (0.6, 128.5)])
L.zone("/+3V3", "In2", (31.0, 116.5, W - 0.6, H - 0.6))

# ---- labels ------------------------------------------------------------------------------------------
L.text("AC BOARD  rev 0.1", 200.0, 118.5, 1.5)
L.text("LIVE: MAINS AND RAIL. ONLY THE EARTH TERMINAL IS SAFE", 62.0, 2.2, 1.0)
for t, x, y in (("OUT 1 L", 36.4, 17.2), ("OUT 2 L", 80.4, 17.2), ("OUT 3 L", 124.4, 17.2), ("GRID L", 170.0, 17.2),
                ("INDUCTOR L", 215.0, 8.0), ("BUS L", 196.0, 48.6), ("INDUCTOR N", 178.0, 99.5), ("GRID N", 193.0, 99.5),
                ("OUTPUTS N", 208.0, 99.5), ("DAMPER N", 223.0, 99.5), ("DAMPER", 13.0, 114.5), ("EARTH", 9.0, 159.5),
                ("RAIL+", 64.5, 153.6), ("MID L", 76.0, 169.3), ("MID N", 92.0, 169.3), ("GRID L", 108.0, 169.3), ("GRID N", 124.0, 169.3)):
    L.text(t, x, y, 1.0)

if not L.route(attempts=int(os.environ.get("PASSES", "30")), extra_drops={"R60": 6, "R61": 6}, seed=int(os.environ.get("SEED", "1"))):
    print("NOT ROUTED:", L.failed)
if "--plot" in sys.argv:
    L.plot(os.path.join(HERE, "build", "plot-a.png"), (0, 0, 120, 86), scale=10)
    L.plot(os.path.join(HERE, "build", "plot-b.png"), (120, 0, 240, 86), scale=10)
    L.plot(os.path.join(HERE, "build", "plot-c.png"), (0, 86, 120, 172), scale=10)
    L.plot(os.path.join(HERE, "build", "plot-d.png"), (120, 86, 240, 172), scale=10)
L.finish("Mains copper: 2.5 mm between voltage groups (1.3 mm at a surface-mount pad). Earth: 8 mm from everything else.")
L.render(os.path.join(HERE, "build", "top.png"), "top")
L.render(os.path.join(HERE, "build", "bottom.png"), "bottom")
