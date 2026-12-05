#!/usr/bin/env python3
"""Place the parts of the battery module board and write an unrouted board file.

Reads the schematic's netlist, loads the footprints, places them, and writes
battery-module-unrouted.kicad_pcb plus a Specctra file for the autorouter.
route.sh then routes it and finish_pcb.py adds the copper fills and checks.

Run:  python3 make_pcb.py      (needs KiCad 9 with its Python module and footprint libraries)
"""
import os, re, subprocess, sys, math
import xml.etree.ElementTree as ET
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
SCH = os.path.join(HERE, "..", "kicad", "battery-module.kicad_sch")
FPLIB = "/usr/share/kicad/footprints/"
OX, OY = 50.0, 50.0          # board origin on the page (mm)
W, H = 150.0, 100.0          # board size (mm)
XB = 122.0                   # centre line of the isolation barrier
KEEP = 3.8                   # half-width of the copper-free strip along the barrier
BAL_Y = 27.0                 # balancing resistors live above this line

mm = pcbnew.FromMM


def P(x, y):
    return pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))


def read_netlist():
    xml = os.path.join(HERE, "build", "netlist.xml")
    os.makedirs(os.path.dirname(xml), exist_ok=True)
    subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadxml", "-o", xml, SCH],
                   check=True, capture_output=True)
    root = ET.parse(xml).getroot()
    comps = {}
    for c in root.find("components"):
        lib, name = c.findtext("footprint").split(":")
        comps[c.get("ref")] = dict(value=c.findtext("value"), lib=lib, fp=name, uuid=c.findtext("tstamps"), pins={})
    for n in root.find("nets"):
        name = n.get("name")
        if name.startswith("unconnected-(") or name.startswith("Net-("):
            name = name.replace("/", "{slash}")          # how KiCad itself spells these names on a board
        for node in n.findall("node"):
            comps[node.get("ref")]["pins"][node.get("pin")] = name
    return comps


def sch_positions():
    """Where each part sits on the schematic, used to pair decoupling capacitors with their chip."""
    txt = open(SCH).read()
    pos = {}
    for m in re.finditer(r'\(symbol\s*\(lib_id "[^"]+"\)\s*\(at ([-\d.]+) ([-\d.]+)[^)]*\).*?\(property "Reference" "([^"]+)"', txt, re.S):
        pos[m.group(3)] = (float(m.group(1)), float(m.group(2)))
    return pos


# ---- fixed positions: (x, y, rotation) of the footprint's courtyard centre, in board millimetres ----
FIXED = {
    "J10": (9.5, 48.0, 90), "TH1": (7.0, 68.0, 90), "TH2": (7.0, 78.0, 90), "TH3": (7.0, 88.0, 90),
    "U1": (42.0, 56.0, 0), "U2": (84.0, 60.0, 0), "Q1": (24.0, 88.0, 0), "R3": (36.0, 93.0, 0),
    "J3": (84.0, 94.5, 90), "SW1": (58.0, 93.0, 0),
    "D20": (98.0, 95.0, 0), "D21": (102.5, 95.0, 0), "D22": (98.0, 88.0, 0), "D23": (102.5, 88.0, 0),
    "D24": (107.0, 88.0, 0), "D25": (111.5, 88.0, 0),
    "U4": (XB, 38.0, 0), "U3": (XB, 52.0, 0), "U7": (XB, 63.0, 0), "U8": (XB, 76.0, 180),
    "J1": (139.5, 34.0, 90), "J2": (139.5, 66.0, 90),
}
for n in range(1, 9):
    k = 100 + 10 * n
    cx = 24.0 + (n - 1) * 11.5
    FIXED[f"R{k + 2}"] = (cx - 2.3, 9.0, 90)
    FIXED[f"R{k + 3}"] = (cx + 2.3, 9.0, 90)
    FIXED[f"Q{k}"] = (cx, 17.6, 90)
    FIXED[f"D{k + 1}"] = (cx - 3.4, 21.6, 0)
    FIXED[f"R{k + 1}"] = (cx + 3.0, 21.6, 0)

GLOBAL = {"GND", "+3V3", "/GND_BUS", "/+5V_BUS", "/VC7"}
BUS_PARTS = {"C27", "C9", "D4", "D5", "R17", "J1", "J2"}
BUS_NETS = ["/+5V_BUS", "/CANH", "/CANL", "/CHG_IN", "/CHG_OUT", "/DSG_IN", "/DSG_OUT", "/GND_BUS", "/LOOP_RTN", "/SPARE", "/WAKE_A"]
POWER_NETS = ["/VTOP"] + [f"/B{n}" for n in range(1, 9)] + [f"/BAL{n}" for n in range(1, 9)]   # carry balancing current


class Placer:
    def __init__(self):
        self.res = 0.25
        self.nx, self.ny = int(W / self.res), int(H / self.res)
        self.grid = [[False] * self.ny for _ in range(self.nx)]

    def box(self, fp, margin):
        cy = fp.GetCourtyard(pcbnew.F_CrtYd)
        bb = cy.BBox() if cy.OutlineCount() else fp.GetBoundingBox(False)
        return (pcbnew.ToMM(bb.GetLeft()) - OX - margin, pcbnew.ToMM(bb.GetTop()) - OY - margin,
                pcbnew.ToMM(bb.GetRight()) - OX + margin, pcbnew.ToMM(bb.GetBottom()) - OY + margin)

    def cells(self, b):
        x0, y0 = max(0, int(b[0] / self.res)), max(0, int(b[1] / self.res))
        x1, y1 = min(self.nx - 1, int(b[2] / self.res)), min(self.ny - 1, int(b[3] / self.res))
        return x0, y0, x1, y1

    def free(self, b):
        if b[0] < 1.0 or b[1] < 1.0 or b[2] > W - 1.0 or b[3] > H - 1.0:
            return False
        x0, y0, x1, y1 = self.cells(b)
        return not any(self.grid[x][y] for x in range(x0, x1 + 1) for y in range(y0, y1 + 1))

    def mark(self, b):
        x0, y0, x1, y1 = self.cells(b)
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                self.grid[x][y] = True

    def block(self, x0, y0, x1, y1):
        self.mark((x0, y0, x1, y1))


def centre_at(fp, x, y, rot):
    """Put the centre of the footprint's courtyard at board position (x, y)."""
    fp.SetPosition(P(0, 0))
    fp.SetOrientationDegrees(rot)
    cy = fp.GetCourtyard(pcbnew.F_CrtYd)
    bb = cy.BBox() if cy.OutlineCount() else fp.GetBoundingBox(False)
    c = bb.Centre()
    fp.SetPosition(pcbnew.VECTOR2I(P(x, y).x - (c.x - P(0, 0).x), P(x, y).y - (c.y - P(0, 0).y)))


def pad_xy(fp, num):
    for p in fp.Pads():
        if p.GetNumber() == num:
            return pcbnew.ToMM(p.GetPosition().x) - OX, pcbnew.ToMM(p.GetPosition().y) - OY
    return None


def main():
    comps = read_netlist()
    spos = sch_positions()
    board = pcbnew.CreateEmptyBoard()
    ds = board.GetDesignSettings()
    ds.SetCopperLayerCount(2)
    ds.m_TrackMinWidth = mm(0.15); ds.m_MinClearance = mm(0.15); ds.m_ViasMinSize = mm(0.6)
    ds.m_MinThroughDrill = mm(0.3); ds.m_CopperEdgeClearance = mm(0.4); ds.m_HoleClearance = mm(0.25)
    ds.m_HoleToHoleMin = mm(0.5); ds.m_ViasMinAnnularWidth = mm(0.13)
    ns = ds.m_NetSettings
    d = ns.GetDefaultNetclass()
    d.SetClearance(mm(0.2)); d.SetTrackWidth(mm(0.25)); d.SetViaDiameter(mm(0.7)); d.SetViaDrill(mm(0.3))
    pw = pcbnew.NETCLASS("Power")
    pw.SetClearance(mm(0.2)); pw.SetTrackWidth(mm(0.5)); pw.SetViaDiameter(mm(0.8)); pw.SetViaDrill(mm(0.4))
    ns.SetNetclass("Power", pw)
    for n in POWER_NETS:
        ns.SetNetclassPatternAssignment(n, "Power")
    bus = pcbnew.NETCLASS("Bus")      # everything on the data-cable side of the isolation barrier
    bus.SetClearance(mm(0.2)); bus.SetTrackWidth(mm(0.25)); bus.SetViaDiameter(mm(0.7)); bus.SetViaDrill(mm(0.3))
    ns.SetNetclass("Bus", bus)
    for n in BUS_NETS:
        ns.SetNetclassPatternAssignment(n, "Bus")

    nets = {}
    for c in comps.values():
        for net in c["pins"].values():
            if net not in nets:
                ni = pcbnew.NETINFO_ITEM(board, net)
                board.Add(ni); nets[net] = ni

    fps = {}
    for ref, c in comps.items():
        fp = pcbnew.FootprintLoad(FPLIB + c["lib"] + ".pretty", c["fp"])
        if fp is None:
            sys.exit("footprint not found: " + c["fp"])
        fp.SetReference(ref); fp.SetValue(c["value"])
        fp.SetFPID(pcbnew.LIB_ID(c["lib"], c["fp"]))
        fp.SetPath(pcbnew.KIID_PATH("/" + c["uuid"]))
        for pad in fp.Pads():
            net = c["pins"].get(pad.GetNumber())
            if net:
                pad.SetNet(nets[net])
        if ref.startswith("JP"):
            # solder jumpers are bare pads: nothing to buy or place (the parts list script leaves them out)
            fp.SetAttributes((fp.GetAttributes() & ~pcbnew.FP_EXCLUDE_FROM_BOM) | pcbnew.FP_EXCLUDE_FROM_POS_FILES)
        # reference labels: keep them on the silkscreen only for parts a person has to find
        keep = ref[0] in "JUH" or ref.startswith("TH") or ref.startswith("SW") or ref in ("D20", "D21", "D22", "D23", "D24", "D25")
        fp.Reference().SetVisible(keep)
        fp.Reference().SetTextSize(pcbnew.VECTOR2I(mm(0.8), mm(0.8))); fp.Reference().SetTextThickness(mm(0.12))
        board.Add(fp); fps[ref] = fp

    pl = Placer()
    # copper-free strip along the isolation barrier, mounting-hole corners, balancing band reserved for its parts
    placed = {}
    for ref, (x, y, rot) in FIXED.items():
        centre_at(fps[ref], x, y, rot)
        pl.mark(pl.box(fps[ref], 0.5)); placed[ref] = True
    for x, y in ((4, 4), (W - 4, 4), (4, H - 4), (W - 4, H - 4)):
        pl.block(x - 4.5, y - 4.5, x + 4.5, y + 4.5)
    pl.block(XB - KEEP - 0.3, 0, XB + KEEP + 0.3, H)
    pl.block(16, 0, 112, BAL_Y)                     # balancing band: only its own parts
    pl.block(30, 44.5, 54, 67.5)                    # breathing room round the monitor chip for its fan-out
    pl.block(73, 49, 95, 71)                        # and round the microcontroller

    def region_ok(ref, b):
        if ref in BUS_PARTS:
            return b[0] >= XB + KEEP + 0.6
        return b[2] <= XB - KEEP - 0.6 and b[0] >= 14.0

    def target(ref):
        c = comps[ref]; pts = []; weak = []
        for pin, net in c["pins"].items():
            for r2, c2 in comps.items():
                if r2 == ref or r2 not in placed:
                    continue
                for pin2, net2 in c2["pins"].items():
                    if net2 == net:
                        xy = pad_xy(fps[r2], pin2)
                        (weak if net in GLOBAL else pts).append(xy)
        if pts:
            return (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)), len(pts)
        return None, 0

    todo = [r for r in comps if r not in placed]
    while todo:
        scored = [(target(r), r) for r in todo]
        scored.sort(key=lambda s: -s[0][1])
        (t, cnt), ref = scored[0]
        if t is None:
            # only power pins (a decoupling capacitor): go next to the nearest chip on the schematic
            sx, sy = spos.get(ref, (0, 0))
            chips = [r for r in placed if r.startswith("U") and r in spos]
            if ref in BUS_PARTS:
                chips = ["U4"]
            near = min(chips, key=lambda r: (spos[r][0] - sx) ** 2 + (spos[r][1] - sy) ** 2)
            bb = pl.box(fps[near], 0)
            t = ((bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2)
        fp = fps[ref]
        best = None
        for radius in [i * 0.5 for i in range(0, 120)]:
            steps = max(1, int(2 * math.pi * radius / 0.5))
            for s in range(steps):
                a = 2 * math.pi * s / steps
                x, y = t[0] + radius * math.cos(a), t[1] + radius * math.sin(a)
                for rot in (0, 90):
                    centre_at(fp, x, y, rot)
                    b = pl.box(fp, 0.45)
                    if region_ok(ref, b) and pl.free(b):
                        best = (x, y, rot); break
                if best:
                    break
            if best:
                break
        if not best:
            sys.exit("no room for " + ref)
        centre_at(fp, *best)
        pl.mark(pl.box(fp, 0.45)); placed[ref] = True
        todo.remove(ref)

    # mounting holes (not in the schematic)
    for i, (x, y) in enumerate(((4, 4), (W - 4, 4), (4, H - 4), (W - 4, H - 4))):
        fp = pcbnew.FootprintLoad(FPLIB + "MountingHole.pretty", "MountingHole_3.2mm_M3")
        fp.SetReference(f"H{i + 1}"); fp.SetValue("M3"); fp.Reference().SetVisible(False)
        fp.SetAttributes(pcbnew.FP_BOARD_ONLY | pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES)
        fp.SetPosition(P(x, y)); board.Add(fp)

    # outline
    for a, b in (((0, 0), (W, 0)), ((W, 0), (W, H)), ((W, H), (0, H)), ((0, H), (0, 0))):
        s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(P(*a)); s.SetEnd(P(*b)); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(0.1)); board.Add(s)

    # isolation barrier: no copper of any kind on either layer
    z = pcbnew.ZONE(board)
    z.SetIsRuleArea(True); z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True); z.SetDoNotAllowCopperPour(True)
    z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
    ls = pcbnew.LSET(); ls.AddLayer(pcbnew.F_Cu); ls.AddLayer(pcbnew.B_Cu); z.SetLayerSet(ls)
    z.SetZoneName("isolation barrier")
    o = z.Outline(); o.NewOutline()
    for x, y in ((XB - KEEP, 0), (XB + KEEP, 0), (XB + KEEP, H), (XB - KEEP, H)):
        o.Append(P(x, y).x, P(x, y).y)
    board.Add(z)

    # silkscreen notes
    def text(s, x, y, size=1.2, layer=pcbnew.F_SilkS, rot=0):
        t = pcbnew.PCB_TEXT(board); t.SetText(s); t.SetPosition(P(x, y)); t.SetLayer(layer)
        t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size))); t.SetTextThickness(mm(size * 0.15))
        t.SetTextAngleDegrees(rot); board.Add(t)
    text("BATTERY MODULE BOARD  rev 0.2", 60, 81.5, 1.5)
    text("8 x LF280K   26 V", 60, 84.5, 1.2)
    text("ISOLATION", XB, 20, 1.0, rot=90)
    text("CELLS", 9.5, 33.5, 1.0); text("DATA IN", 139.5, 22, 1.0); text("DATA OUT", 139.5, 78.5, 1.0)
    text("HOT: balancing resistors", 64, 2.2, 1.0)
    for i, name in enumerate(("T1", "T2", "T3")):
        text(name, 12.5, 68 + 10 * i, 1.0)

    out = os.path.join(HERE, "build", "battery-module-unrouted.kicad_pcb")
    board.SetFileName(out)
    pcbnew.SaveBoard(out, board)
    ok = pcbnew.ExportSpecctraDSN(board, os.path.join(HERE, "build", "battery-module.dsn"))
    print("wrote", out, "dsn", ok, "parts", len(fps))


if __name__ == "__main__":
    main()
