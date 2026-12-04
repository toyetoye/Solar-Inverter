#!/usr/bin/env python3
"""Board layout of the control board: 228 x 150 mm, four copper layers.

Left of the isolation strip: the battery-side controller, its supplies, hardware trips and connectors.
Right of it: the rail-side controller. Top right corner, behind its own strip: the display connector.
Only the three isolator chips cross a strip. Inner layer 1 is a ground plane and inner layer 2 a 3.3 V plane,
each cut into the same three parts. All signals are routed on the two outer layers.

Run:  python3 make_pcb.py
"""
import os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "common"))
import pcblib

W, H = 228.0, 150.0
XS0, XS1 = 110.0, 118.0          # copper-free between the battery side and the rail side
DX, DY = 202.0, 24.0             # the display corner is right of DX and above DY, behind an 8 mm strip
L = pcblib.Layout("control", HERE, W, H, layers=4)
ISOLATORS = {"U50", "U51", "U52"}

# ---- which side every net is on: follow the parts outward from the three grounds -----------------------
side_of = {"/BGND": "B", "/RGND": "R", "/GND_S": "S"}
todo = True
while todo:
    todo = False
    for ref, c in L.comps.items():
        halves = [c["pins"]] if ref not in ISOLATORS else [{p: n for p, n in c["pins"].items() if int(p) <= 4},
                                                            {p: n for p, n in c["pins"].items() if int(p) > 4}]
        for pins in halves:
            sides = {side_of[n] for n in pins.values() if n in side_of}
            assert len(sides) <= 1, (ref, "joins two sides", sides)
            for n in pins.values():
                if sides and n not in side_of and not n.startswith("unconnected-"):
                    side_of[n] = next(iter(sides)); todo = True


def group(net):
    n = net.lstrip("/")
    if net.startswith("unconnected-") or not n:
        return "N_NONE"
    if re.fullmatch(r"V(PK|SG)(_IN|\d)_B", n):
        return "B_" + n                              # the battery-voltage divider: every node its own group
    return side_of[net] + "_LOGIC"


SUPPLY = r"/?(\+12V\w*|\+5V\w*|\+15V\w*|\+3V3_[BR]|V_COIL)"
WIDE = r"/?(\+12V\w*|\+5V\w*|\+15V\w*|V_COIL|COIL_\w+|PRE_C\w*)"      # not the 3.3 V: it reaches fine-pitch pins
L.group_of = group
L.clear_dom = {"B": (1.0, 0.5)}
L.wide = lambda net: bool(re.fullmatch(WIDE, net))
L.thermal_refs = {r for r in L.comps if r.startswith("J")} | {"C30", "C40"}
L.fine_first = True; L.quad_fanout = True
side = lambda ref: side_of[next(n for n in L.comps[ref]["pins"].values() if n in side_of)]
L.outline()
L.strip(XS0, 0, XS1, H)
L.strip(DX - 8.0, 0, DX, DY + 8.0); L.strip(DX, DY, W, DY + 8.0)
for x, y in ((4, 4), (4, 146), (224, 146), (188, 4), (104, 4)):
    L.hole(x, y)


def parts(a, b=None, value=None):
    """Two-pin parts between nets a and b (any second net if b is None)."""
    out = []
    for ref, c in L.comps.items():
        nets = set(c["pins"].values())
        if len(c["pins"]) == 2 and "/" + a in nets and (b is None or nets == {"/" + a, "/" + b}) and ref not in L.placed \
                and (value is None or c["value"] == value):
            out.append(ref)
    return sorted(out, key=lambda r: int(re.sub(r"\D", "", r)))


# ---- battery side: connectors ---------------------------------------------------------------------------
for j, y in (("J11", 16.0), ("J12", 50.0), ("J13", 84.0)):
    L.put(j, 5.5, y, 0, pad=1, margin=2.5)            # stage ribbons down the left edge
L.put("J30", 22.0, 7.0, 0); L.put("C30", 33.0, 7.0, 0); L.put("J33", 72.0, 4.5, 90); L.put("J34", 86.0, 4.5, 90)
L.put("J35", 98.0, 12.0, 0)
L.put("J20", 22.0, 141.5, 0); L.put("J21", 41.0, 143.5, 0); L.put("J22", 58.0, 142.0, 0); L.put("J31", 76.0, 142.0, 0)
L.put("J36", 90.0, 143.5, 0); L.put("J32", 101.0, 143.5, 0)
L.put("U1", 58.0, 62.0, 180, margin=0.4)        # turned so that the 12 stage drive pins face the stage connectors; L.put("J39", 30.0, 100.0, 90)
L.put("U50", 114.0, 58.0, 0); L.put("U51", 114.0, 80.0, 0)
L.put("U63", 90.0, 44.0, 0, margin=3.0); L.put("U64", 90.0, 64.0, 0, margin=3.0); L.put("U65", 90.0, 84.0, 0, margin=3.0)
L.put("U20", 41.0, 130.0, 0, margin=3.0); L.put("U22", 40.0, 116.0, 0, margin=3.0); L.put("U21", 22.0, 126.0, 0, margin=3.0)
L.put("U60", 44.0, 9.0, 0, margin=3.0); L.put("L1", 52.0, 9.0, 0); L.put("U61", 62.0, 18.0, 0, margin=3.0)
L.put("SW1", 100.0, 104.0, 0)
# the two battery-voltage dividers climb from J22, 1 mm clear of everything else
for tag, x in (("VPK", "J22.1"), ("VSG", "J22.3")):
    px, py = L.pad_xy(*x.split("."))
    nodes = [f"{tag}_IN_B"] + [f"{tag}{i}_B" for i in range(1, 6)]
    for i in range(5):
        L.put(parts(nodes[i], nodes[i + 1])[0], px, py - 8.0 - 4.2 * i, 270 if i % 2 == 0 else 90)

# ---- rail side: connectors ------------------------------------------------------------------------------
L.put("J40", 126.0, 7.0, 0); L.put("J41", 138.0, 7.0, 0); L.put("C40", 149.0, 7.0, 0)
L.put("U66", 160.0, 9.0, 0, margin=3.0); L.put("L2", 168.0, 9.0, 0); L.put("U68", 160.0, 22.0, 0, margin=3.0); L.put("L3", 168.0, 22.0, 0)
L.put("U67", 180.0, 22.0, 0, margin=3.0)
L.put("J52", 219.0, 40.0, 0, pad=1, margin=2.5); L.put("J51", 219.0, 96.0, 0, pad=1, margin=2.5)
L.put("J50", 190.0, 143.0, 90, pad=1, margin=2.5)
L.put("J53", 126.0, 142.0, 0); L.put("J54", 138.0, 142.0, 0); L.put("J55", 150.0, 142.0, 0); L.put("J42", 162.0, 142.0, 0)
L.put("J56", 174.5, 143.5, 0)
L.put("U2", 170.0, 78.0, 0, margin=0.4); L.put("J49", 140.0, 118.0, 90)
L.put("U70", 134.0, 44.0, 0, margin=3.0); L.put("U71", 134.0, 64.0, 0, margin=3.0); L.put("U72", 134.0, 84.0, 0, margin=3.0)
L.put("U43", 202.0, 58.0, 0, margin=3.0); L.put("U44", 150.0, 100.0, 0, margin=3.0)
L.put("SW2", 126.0, 104.0, 0)

# ---- display corner -------------------------------------------------------------------------------------
L.put("U52", DX - 4.0, 12.0, 0); L.put("J60", 216.0, 6.0, 0)
CORNER = (DX + 0.6, 1.5, W - 1.5, DY - 0.6)
for r in [r for r in L.comps if r not in L.placed and side(r) == "S"]:
    L.near(r, "U52.7", CORNER)
L.block(DX - 9.0, 0, W, DY + 9.0)

# ---- supply capacitors: one beside every supply pin, the large ones at the regulators ---------------------
BAT = (1.5, 1.5, XS0 - 1.0, H - 1.5); RAIL = (XS1 + 1.0, 1.5, W - 1.5, H - 1.5)
REG = {"B": BAT, "R": RAIL}
GND = {"B": "/BGND", "R": "/RGND"}
RING = 15.0
weak = {n for n in L.nets if re.fullmatch(SUPPLY, n)} | set(GND.values())


def cap_at(pin, value=None):
    ref, num = pin.split(".")
    net = L.comps[ref]["pins"][num]; s = side(ref)
    found = parts(net.lstrip("/"), GND[s].lstrip("/"), value) or (parts(net.lstrip("/"), GND[s].lstrip("/")) if value is None else [])
    if found:
        L.near(found[0], pin, REG[s])
    return bool(found)


for u in sorted(L.comps):
    c = L.comps[u]
    if c["value"] == "TPS54202":
        ind = [r for r in L.comps if r.startswith("L") and c["pins"]["2"] in L.comps[r]["pins"].values()][0]
        for _ in range(2):
            cap_at(u + ".3", "10u 25V"); cap_at(ind + ".2", "22u")
    if c["value"] == "AMS1117-3.3":
        cap_at(u + ".3", "10u"); cap_at(u + ".2", "22u")
def decouple(u):
    for num, net in sorted(L.comps[u]["pins"].items(), key=lambda kv: int(kv[0])):
        if net in weak and net not in GND.values():
            cap_at(f"{u}.{num}", "100n")


# each controller: a clear square for its fan-out, then its capacitors, crystal and analogue supply filter round it
for u, y, x in (("U1", "Y1", "_B"), ("U2", "Y2", "_R")):
    pin = lambda name: next(n for n, v in L.comps[u]["pins"].items() if v == "/" + name + x)
    cx = sum(L.pad_xy(u, n)[0] for n in L.comps[u]["pins"]) / 64; cy = sum(L.pad_xy(u, n)[1] for n in L.comps[u]["pins"]) / 64
    L.block(cx - RING, cy - RING, cx + RING, cy + RING)
    decouple(u)
    L.near(y, f"{u}.{pin('OSC_IN')}", REG[side(u)])
    for r in parts("OSC_IN" + x) + parts("OSC_OUT" + x):
        L.near(r, y + ".1", REG[side(u)])
    for r in parts("VDDA" + x):
        L.near(r, f"{u}.{pin('VDDA')}", REG[side(u)])
    for r in parts("NRST" + x):
        L.near(r, f"{u}.{pin('NRST')}", REG[side(u)])
for u in sorted((r for r in L.comps if r.startswith("U") and r not in ("U1", "U2")), key=lambda r: -len(L.comps[r]["pins"])):
    decouple(u)
for s, u in (("B", "U1"), ("R", "U2")):                 # whatever is left goes round the controller of its side
    for r in [r for r in L.comps if r not in L.placed and set(L.comps[r]["pins"].values()) <= weak and side(r) == s]:
        L.near(r, u + ".1", REG[s])

L.autoplace(lambda ref: REG[side(ref)], weak=weak)

# ---- copper areas ------------------------------------------------------------------------------------
BA = (0.6, 0.6, XS0 - 0.2, H - 0.6)
RA = [(XS1 + 0.2, 0.6), (DX - 8.2, 0.6), (DX - 8.2, DY + 8.2), (W - 0.6, DY + 8.2), (W - 0.6, H - 0.6), (XS1 + 0.2, H - 0.6)]
SA = (DX + 0.2, 0.6, W - 0.6, DY - 0.2)
L.zone("/BGND", "In1", BA); L.zone("/+3V3_B", "In2", BA)
L.zone("/RGND", "In1", RA); L.zone("/+3V3_R", "In2", RA)
L.zone("/GND_S", "In1", SA); L.zone("/+5V_S", "In2", SA)

# ---- labels ------------------------------------------------------------------------------------------
L.text("CONTROL BOARD  rev 0.1", 60.0, 2.2, 1.2)
L.text("BATTERY SIDE", 112.0, 132.0, 1.0, rot=90); L.text("RAIL SIDE: LIVE", 116.0, 132.0, 1.0, rot=90)
L.text("ISOLATION", 114.0, 30.0, 1.2, rot=90); L.text("ISOLATION", 114.0, 115.0, 1.2, rot=90)
for t, x, y in (("STAGE 1", 16.0, 13.0), ("STAGE 2", 16.0, 47.0), ("STAGE 3", 16.0, 81.0), ("12V IN", 22.0, 13.5),
                ("FAN 1", 72.0, 8.5), ("FAN 2", 86.0, 8.5), ("AIR NTC", 98.0, 17.0), ("BATTERY MODULES", 22.0, 133.5),
                ("SHUNT", 41.0, 138.5), ("BAT+ SENSE", 58.0, 148.3), ("CONTACTOR", 76.0, 148.7), ("PRE-CHG", 90.0, 148.2),
                ("PILOT", 101.0, 138.5), ("15V A", 126.0, 13.5), ("15V B", 138.0, 13.5), ("GATE 1", 126.0, 135.5),
                ("GATE 2", 138.0, 135.5), ("GATE 3", 150.0, 135.5), ("RELAY 12V", 162.0, 135.5), ("LEAK", 174.5, 138.5),
                ("RAIL BOARD", 201.0, 135.0), ("AC BOARD", 209.5, 33.5), ("BRIDGE", 210.5, 90.0), ("DISPLAY", 216.0, 12.5),
                ("CLEAR TRIP", 100.0, 108.5), ("CLEAR TRIP", 126.0, 108.5)):
    L.text(t, x, y, 1.0)

if not L.route_negotiated(rounds=int(os.environ.get("ROUNDS", "150"))):
    print("NOT ROUTED:", L.failed)
if "--plot" in sys.argv:
    L.plot(os.path.join(HERE, "build", "plot-a.png"), (0, 0, 114, 75), scale=10)
    L.plot(os.path.join(HERE, "build", "plot-b.png"), (114, 0, 228, 75), scale=10)
    L.plot(os.path.join(HERE, "build", "plot-c.png"), (0, 75, 114, 150), scale=10)
    L.plot(os.path.join(HERE, "build", "plot-d.png"), (114, 75, 228, 150), scale=10)
L.finish("Battery side: 1.0 mm between the battery-voltage divider nodes and anything else (0.5 mm at a surface-mount pad). "
         "Across a strip: 8 mm.")
L.render(os.path.join(HERE, "build", "top.png"), "top")
L.render(os.path.join(HERE, "build", "bottom.png"), "bottom")
