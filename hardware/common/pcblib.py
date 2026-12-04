"""Shared board builder for the main-unit boards: placement, copper areas, routing, checks.

A board's make_pcb.py creates a Layout, places the parts, declares the copper areas for the power nets,
and calls route() and finish(). Signals are routed on the two outer layers by a plain maze router on a
0.25 mm grid; power nets are carried by copper areas, on the inner layers where the board has four.

Every net belongs to a voltage group (for example the battery positive, or one switching node). Copper of
different groups is kept further apart than copper of the same group. KiCad's own design-rule check, run
by finish(), is the judge of the result.

Needs KiCad 9 with its Python module and footprint libraries, numpy, scipy, numba and matplotlib.
"""
import heapq, json, math, os, random, subprocess, sys
import xml.etree.ElementTree as ET
import numpy as np
from numba import njit
from matplotlib.path import Path
from scipy import ndimage
import pcbnew

FPLIB = "/usr/share/kicad/footprints/"
COMMON = os.path.dirname(os.path.abspath(__file__))
OX, OY = 30.0, 30.0            # board origin on the page (mm)
G = 0.25                       # routing grid
CL = 0.2                       # clearance between nets of the same group
W_THIN, W_WIDE = 0.25, 0.5
VIA_D, VIA_DRILL = 0.7, 0.3
EDGE = 0.5
LANE = 2.0
FANIN = 0.9                    # from the inner end of a pad to its via under a four-sided chip
BAND, BANDCOST = 4.0, 3.0      # round the fan-out, a ring this wide where track length costs this many times more
FAN_R = 4.9                    # the fan-out of such a chip ends this far beyond the outer ends of its pads
SLOP = 0.06
MULTI = -1
mm = pcbnew.FromMM
LAYERS = {"F": pcbnew.F_Cu, "In1": pcbnew.In1_Cu, "In2": pcbnew.In2_Cu, "B": pcbnew.B_Cu}


def P(x, y):
    return pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))


@njit(cache=True)
def astar(passable, viaok, thru, sources, target, drop, tx, ty, nx, ny, via_cost, hw, pen, viapen):
    """Cheapest path from any source cell to a target cell, or to a cell where a via may drop to a plane.
    Arrays over layer, x, y are flat. Returns (end cell, 1 if it ends with a drop via, predecessor array)."""
    plane = nx * ny
    dist = np.full(2 * plane, 1e18)
    prev = np.full(2 * plane, -1, np.int32)
    heap = [(0.0, 0)]
    heap.pop()
    for s in sources:
        dist[s] = 0.0
        x = (s % plane) // ny; y = s % ny
        dx = abs(x - tx); dy = abs(y - ty)
        heapq.heappush(heap, (hw * (max(dx, dy) + 0.4142 * min(dx, dy)), s))
    steps = ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1))
    while len(heap) > 0:
        f, i = heapq.heappop(heap)
        lay = i // plane; xy = i % plane; x = xy // ny; y = xy % ny
        d = dist[i]
        dxh = abs(x - tx); dyh = abs(y - ty)
        h = hw * (max(dxh, dyh) + 0.4142 * min(dxh, dyh))
        if f > d + h + 1e-9:
            continue
        if target[i]:
            return i, 0, prev
        if drop[xy] and viaok[xy]:
            return i, 1, prev
        base = lay * plane
        for k in range(8):
            sx, sy = steps[k]
            x2 = x + sx; y2 = y + sy
            if x2 < 0 or y2 < 0 or x2 >= nx or y2 >= ny:
                continue
            j = base + x2 * ny + y2
            if not passable[j]:
                continue
            c = 1.0
            if k >= 4:
                if not (passable[base + x2 * ny + y] and passable[base + x * ny + y2]):
                    continue
                c = 1.4142
            nd = d + c * pen[j]
            if nd < dist[j]:
                dist[j] = nd; prev[j] = i
                dx = abs(x2 - tx); dy = abs(y2 - ty)
                heapq.heappush(heap, (nd + hw * (max(dx, dy) + 0.4142 * min(dx, dy)), j))
        other = (1 - lay) * plane + xy
        if passable[other] and (thru[xy] or viaok[xy]):
            nd = d + (0.0 if thru[xy] else via_cost + viapen[xy])
            if nd < dist[other]:
                dist[other] = nd; prev[other] = i
                heapq.heappush(heap, (nd + h, other))
    return -1, 0, prev


class Layout:
    def __init__(self, name, here, W, H, layers=4, title=""):
        self.name, self.here, self.W, self.H, self.nl = name, here, W, H, layers
        self.NX, self.NY = int(round(W / G)) + 1, int(round(H / G)) + 1
        self.sch = os.path.join(here, name + ".kicad_sch")
        self.build = os.path.join(here, "build"); os.makedirs(self.build, exist_ok=True)
        self.comps = self._netlist()
        self.board = pcbnew.CreateEmptyBoard()
        self.board.SetCopperLayerCount(layers)
        ds = self.board.GetDesignSettings()
        ds.m_TrackMinWidth = mm(0.2); ds.m_MinClearance = mm(0.2); ds.m_ViasMinSize = mm(0.6)
        ds.m_MinThroughDrill = mm(0.3); ds.m_CopperEdgeClearance = mm(0.4); ds.m_HoleClearance = mm(0.25)
        ds.m_HoleToHoleMin = mm(0.5); ds.m_ViasMinAnnularWidth = mm(0.13)
        d = ds.m_NetSettings.GetDefaultNetclass()
        d.SetClearance(mm(CL)); d.SetTrackWidth(mm(W_THIN)); d.SetViaDiameter(mm(VIA_D)); d.SetViaDrill(mm(VIA_DRILL))
        self.nets = {}
        for c in self.comps.values():
            for net in c["pins"].values():
                if net not in self.nets:
                    ni = pcbnew.NETINFO_ITEM(self.board, net)
                    self.board.Add(ni); self.nets[net] = ni
        self.fps = {}
        for ref, c in self.comps.items():
            path = os.path.join(COMMON, c["lib"] + ".pretty") if c["lib"] == "main-unit" else FPLIB + c["lib"] + ".pretty"
            fp = pcbnew.FootprintLoad(path, c["fp"])
            if fp is None:
                sys.exit("footprint not found: " + c["lib"] + ":" + c["fp"])
            fp.SetReference(ref); fp.SetValue(c["value"])
            fp.SetFPID(pcbnew.LIB_ID(c["lib"], c["fp"]))
            fp.SetPath(pcbnew.KIID_PATH("/" + c["uuid"]))
            for pad in fp.Pads():
                net = c["pins"].get(pad.GetNumber())
                if net:
                    pad.SetNet(self.nets[net])
            fp.SetAttributes(fp.GetAttributes() & ~pcbnew.FP_EXCLUDE_FROM_BOM & ~pcbnew.FP_BOARD_ONLY)
            if c["dnp"]:
                fp.SetAttributes(fp.GetAttributes() | pcbnew.FP_DNP)
            fp.Reference().SetTextSize(pcbnew.VECTOR2I(mm(0.8), mm(0.8))); fp.Reference().SetTextThickness(mm(0.12))
            fp.Value().SetVisible(False)
            self.board.Add(fp); self.fps[ref] = fp
        self.placed = {}
        self.res = 0.25
        self.occ = np.zeros((int(W / self.res) + 2, int(H / self.res) + 2), bool)
        self.zones = []            # dict(net, layer, pts, hard, prio, thermal)
        self.strips = []           # copper-free strips (x0, y0, x1, y1), all layers
        self.holes = []
        self.novias = []           # rectangles where the router may not place a via
        self.group_of = lambda net: "A"
        self.clear_dom = {}        # domain letter -> (clearance between groups, clearance to an SMD pad)
        self.barrier_mm = 8.0
        self.wide = lambda net: False
        self.thermal_refs = set()
        self.fine_first = False    # route the nets that reach fine-pitch pins before the others
        self.quad_fanout = False   # four-sided fine-pitch chips: every second pin leaves through a via under the chip
        self.texts = []

    # ---- netlist ----------------------------------------------------------------------------------
    def _netlist(self):
        xml = os.path.join(self.build, "netlist.xml")
        subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadxml", "-o", xml, self.sch],
                       check=True, capture_output=True)
        root = ET.parse(xml).getroot()
        comps = {}
        for c in root.find("components"):
            lib, fpname = c.findtext("footprint").split(":")
            props = {p.get("name"): p.get("value") for p in c.findall("property")}
            fields = {f.get("name"): (f.text or "") for f in c.find("fields")} if c.find("fields") is not None else {}
            comps[c.get("ref")] = dict(value=c.findtext("value"), lib=lib, fp=fpname, uuid=c.findtext("tstamps"), pins={},
                                       dnp="dnp" in props, fields=fields)
        for n in root.find("nets"):
            name = n.get("name")
            if name.startswith("unconnected-(") or name.startswith("Net-("):
                name = name.replace("/", "{slash}")
            for node in n.findall("node"):
                comps[node.get("ref")]["pins"][node.get("pin")] = name
        return comps

    # ---- placement --------------------------------------------------------------------------------
    def _bbox(self, fp, margin=0.0):
        cy = fp.GetCourtyard(pcbnew.F_CrtYd)
        bb = cy.BBox() if cy.OutlineCount() else fp.GetBoundingBox(False)
        return (pcbnew.ToMM(bb.GetLeft()) - OX - margin, pcbnew.ToMM(bb.GetTop()) - OY - margin,
                pcbnew.ToMM(bb.GetRight()) - OX + margin, pcbnew.ToMM(bb.GetBottom()) - OY + margin)

    def _mark(self, b):
        x0, y0 = max(0, int(b[0] / self.res)), max(0, int(b[1] / self.res))
        x1, y1 = min(self.occ.shape[0] - 1, int(b[2] / self.res)), min(self.occ.shape[1] - 1, int(b[3] / self.res))
        self.occ[x0:x1 + 1, y0:y1 + 1] = True

    def _free(self, b, edge=1.0):
        if b[0] < edge or b[1] < edge or b[2] > self.W - edge or b[3] > self.H - edge:
            return False
        x0, y0 = max(0, int(b[0] / self.res)), max(0, int(b[1] / self.res))
        x1, y1 = int(b[2] / self.res), int(b[3] / self.res)
        return not self.occ[x0:x1 + 1, y0:y1 + 1].any()

    def block(self, x0, y0, x1, y1):
        """Keep automatically placed parts out of this rectangle."""
        self._mark((x0, y0, x1, y1))

    def _centre(self, fp, x, y, rot):
        fp.SetPosition(P(0, 0)); fp.SetOrientationDegrees(rot)
        cy = fp.GetCourtyard(pcbnew.F_CrtYd)
        bb = cy.BBox() if cy.OutlineCount() else fp.GetBoundingBox(False)
        c = bb.Centre()
        fp.SetPosition(pcbnew.VECTOR2I(P(x, y).x - (c.x - P(0, 0).x), P(x, y).y - (c.y - P(0, 0).y)))

    def put(self, ref, x, y, rot=0, pad=None, margin=0.4):
        """Fix a part. With pad given, that pad's centre lands on (x, y); otherwise the courtyard centre does."""
        fp = self.fps[ref]
        if pad is None:
            self._centre(fp, x, y, rot)
        else:
            fp.SetPosition(P(0, 0)); fp.SetOrientationDegrees(rot)
            pp = [p for p in fp.Pads() if p.GetNumber() == str(pad)][0].GetPosition()
            fp.SetPosition(pcbnew.VECTOR2I(P(x, y).x - (pp.x - P(0, 0).x), P(x, y).y - (pp.y - P(0, 0).y)))
        self._mark(self._bbox(fp, margin)); self.placed[ref] = True

    def pad_xy(self, ref, num):
        for p in self.fps[ref].Pads():
            if p.GetNumber() == str(num):
                return pcbnew.ToMM(p.GetPosition().x) - OX, pcbnew.ToMM(p.GetPosition().y) - OY
        raise KeyError(f"{ref}.{num}")

    def near(self, ref, where, region=None, rots=(0, 90, 180, 270), margin=0.4, step=0.5):
        """Place a part in the free spot nearest to 'where': an (x, y) point or a 'REF.pad' string."""
        if isinstance(where, str):
            r, n = where.split(".")
            where = self.pad_xy(r, n)
        fp = self.fps[ref]
        for radius in [i * step for i in range(0, 400)]:
            steps = max(1, int(2 * math.pi * radius / step))
            for s in range(steps):
                a = 2 * math.pi * s / steps
                x, y = where[0] + radius * math.cos(a), where[1] + radius * math.sin(a)
                for rot in rots:
                    self._centre(fp, x, y, rot)
                    b = self._bbox(fp, margin)
                    if (region is None or (b[0] >= region[0] and b[1] >= region[1] and b[2] <= region[2] and b[3] <= region[3])) \
                            and self._free(b):
                        self._mark(b); self.placed[ref] = True
                        return
        sys.exit("no room for " + ref)

    def autoplace(self, region_of, weak=()):
        """Place every part not yet placed next to the pads it connects to. region_of(ref) gives its allowed rectangle."""
        weak = set(weak)
        todo = [r for r in self.comps if r not in self.placed]
        while todo:
            best = None
            for ref in todo:
                pts = []
                for pin, net in self.comps[ref]["pins"].items():
                    if net in weak:
                        continue
                    for r2 in self.placed:
                        for pin2, net2 in self.comps[r2]["pins"].items():
                            if net2 == net:
                                pts.append(self.pad_xy(r2, pin2))
                if best is None or len(pts) > best[0]:
                    best = (len(pts), ref, pts)
            n, ref, pts = best
            if not pts:
                sys.exit(f"{ref} has no placed neighbour: give it a position")
            # nearest connected pad counts most: take the centroid of the three nearest to their own centroid
            cx = sum(p[0] for p in pts) / len(pts); cy = sum(p[1] for p in pts) / len(pts)
            pts.sort(key=lambda p: (p[0] - cx) ** 2 + (p[1] - cy) ** 2)
            pts = pts[:3]
            t = (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))
            self.near(ref, t, region_of(ref), rots=(0, 90))
            todo.remove(ref)

    def hole(self, x, y, d=3.2):
        fp = pcbnew.FootprintLoad(FPLIB + "MountingHole.pretty", "MountingHole_3.2mm_M3")
        fp.SetReference(f"H{len(self.holes) + 1}"); fp.SetValue("M3"); fp.Reference().SetVisible(False)
        fp.Value().SetVisible(False)
        fp.SetAttributes(pcbnew.FP_BOARD_ONLY | pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES)
        fp.SetPosition(P(x, y)); self.board.Add(fp)
        self.holes.append((x, y)); self._mark((x - 4.2, y - 4.2, x + 4.2, y + 4.2))

    def novia(self, x0, y0, x1, y1):
        """No vias here (for example where a via would cut a pad off from its plane)."""
        self.novias.append((x0, y0, x1, y1))

    def strip(self, x0, y0, x1, y1, name="isolation barrier"):
        """A strip with no copper on any layer."""
        self.strips.append((x0, y0, x1, y1))
        self._mark((x0 - 0.3, y0, x1 + 0.3, y1))
        z = pcbnew.ZONE(self.board)
        z.SetIsRuleArea(True); z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True); z.SetDoNotAllowCopperPour(True)
        z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
        ls = pcbnew.LSET()
        for l in list(LAYERS.values())[:4] if self.nl == 4 else (pcbnew.F_Cu, pcbnew.B_Cu):
            ls.AddLayer(l)
        z.SetLayerSet(ls); z.SetZoneName(name)
        o = z.Outline(); o.NewOutline()
        for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
            o.Append(P(x, y).x, P(x, y).y)
        self.board.Add(z)

    def zone(self, net, layer, pts, hard=True, prio=0):
        """A copper area. pts: corner list, or (x0, y0, x1, y1) for a rectangle. layer: F, In1, In2 or B."""
        if len(pts) == 4 and not isinstance(pts[0], (tuple, list)):
            x0, y0, x1, y1 = pts
            pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        self.zones.append(dict(net=net, layer=layer, pts=list(pts), hard=hard, prio=prio))

    def text(self, s, x, y, size=1.2, rot=0, layer=pcbnew.F_SilkS):
        t = pcbnew.PCB_TEXT(self.board); t.SetText(s); t.SetPosition(P(x, y)); t.SetLayer(layer)
        t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size))); t.SetTextThickness(mm(size * 0.15))
        t.SetTextAngleDegrees(rot); self.board.Add(t)

    def outline(self):
        W, H = self.W, self.H
        for a, b in (((0, 0), (W, 0)), ((W, 0), (W, H)), ((W, H), (0, H)), ((0, H), (0, 0))):
            s = pcbnew.PCB_SHAPE(self.board); s.SetShape(pcbnew.SHAPE_T_SEGMENT)
            s.SetStart(P(*a)); s.SetEnd(P(*b)); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(0.1)); self.board.Add(s)

    # ---- groups and clearances --------------------------------------------------------------------
    def _gcl(self, group, smd=False):
        c = self.clear_dom.get(group[0], (0.0, 0.0))
        return c[1] if smd else c[0]

    # ---- routing ----------------------------------------------------------------------------------
    def _mask(self, pts):
        """Grid cells inside a polygon."""
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
        x0 = max(0, int(min(xs) / G)); x1 = min(self.NX - 1, int(max(xs) / G) + 1)
        y0 = max(0, int(min(ys) / G)); y1 = min(self.NY - 1, int(max(ys) / G) + 1)
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) * G, np.arange(y0, y1 + 1) * G, indexing="ij")
        inside = Path(pts).contains_points(np.column_stack([gx.ravel(), gy.ravel()]), radius=1e-9).reshape(gx.shape)
        m = np.zeros((self.NX, self.NY), bool)
        m[x0:x1 + 1, y0:y1 + 1] = inside
        return m

    @staticmethod
    def _grow(mask, r):
        if r <= 0:
            return mask
        return ndimage.distance_transform_edt(~mask) * G < r

    @staticmethod
    def _shrink(mask, r):
        return ndimage.distance_transform_edt(mask) * G > r

    def _stamp_rect(self, lay, cx, cy, hw, hh, net, grp, gcl, round_=False):
        NX, NY = self.NX, self.NY
        for arr, e, val in ((self.thin, CL + W_THIN / 2, net), (self.widem, CL + W_WIDE / 2, net), (self.viam, CL + VIA_D / 2, net),
                            (self.grp, gcl + 0.4, grp)):
            if arr is self.grp and (grp == 0 or gcl <= 0):
                continue
            e = e + SLOP
            x0 = max(0, int((cx - hw - e) / G)); x1 = min(NX, int((cx + hw + e) / G) + 2)
            y0 = max(0, int((cy - hh - e) / G)); y1 = min(NY, int((cy + hh + e) / G) + 2)
            if x0 >= x1 or y0 >= y1:
                continue
            xs = np.arange(x0, x1) * G; ys = np.arange(y0, y1) * G
            if round_:
                r = min(hw, hh)
                dx = np.maximum(np.abs(xs - cx) - (hw - r), 0.0)[:, None]; dy = np.maximum(np.abs(ys - cy) - (hh - r), 0.0)[None, :]
                mask = (dx * dx + dy * dy) < (r + e) ** 2
            else:
                dx = np.maximum(np.abs(xs - cx) - hw, 0.0)[:, None]; dy = np.maximum(np.abs(ys - cy) - hh, 0.0)[None, :]
                mask = (dx * dx + dy * dy) < e * e
            reg = arr[lay, x0:x1, y0:y1]
            free = mask & (reg == 0); clash = mask & (reg != 0) & (reg != val)
            reg[free] = val; reg[clash] = MULTI

    def _stamp_mask(self, lay, mask, net, grp, gcl):
        for arr, e, val in ((self.thin, CL + W_THIN / 2, net), (self.widem, CL + W_WIDE / 2, net), (self.viam, CL + VIA_D / 2, net),
                            (self.grp, gcl + 0.4, grp)):
            if arr is self.grp and (grp == 0 or gcl <= 0):
                continue
            m = self._grow(mask, e + SLOP)
            reg = arr[lay]
            free = m & (reg == 0); clash = m & (reg != 0) & (reg != val)
            reg[free] = val; reg[clash] = MULTI

    def _pads(self):
        pads = []
        for fp in self.board.GetFootprints():
            fbb = fp.GetBoundingBox(False)
            fcx = pcbnew.ToMM(fbb.Centre().x) - OX; fcy = pcbnew.ToMM(fbb.Centre().y) - OY
            for pad in fp.Pads():
                if not pad.IsOnCopperLayer():          # paste-only apertures carry no copper
                    continue
                bb = pad.GetBoundingBox()
                cx = pcbnew.ToMM(bb.Centre().x) - OX; cy = pcbnew.ToMM(bb.Centre().y) - OY
                hw = pcbnew.ToMM(bb.GetWidth()) / 2; hh = pcbnew.ToMM(bb.GetHeight()) / 2
                att = pad.GetAttribute()
                pads.append(dict(ref=fp.GetReference(), num=pad.GetNumber(), net=pad.GetNetname(), cx=cx, cy=cy, hw=hw, hh=hh,
                                 fcx=fcx, fcy=fcy, through=att in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH),
                                 npth=att == pcbnew.PAD_ATTRIB_NPTH,
                                 round=pad.GetShape(pcbnew.F_Cu) in (pcbnew.PAD_SHAPE_CIRCLE, pcbnew.PAD_SHAPE_OVAL),
                                 drill=pcbnew.ToMM(pad.GetDrillSize().x)))
        return pads

    @staticmethod
    def _depth(p, x, y):
        """How far a grid point lies inside a pad, measured from the pad's edge."""
        dx = abs(x * G - p["cx"]); dy = abs(y * G - p["cy"])
        if not p["round"]:
            return min(p["hw"] - dx, p["hh"] - dy)
        r = min(p["hw"], p["hh"])
        ex = max(dx - (p["hw"] - r), 0.0); ey = max(dy - (p["hh"] - r), 0.0)
        return r - math.hypot(ex, ey)

    def _inside(self, p, x, y):
        if not p["round"]:
            return True
        r = min(p["hw"], p["hh"]) - 0.1
        ex = max(abs(x * G - p["cx"]) - (p["hw"] - min(p["hw"], p["hh"])), 0.0)
        ey = max(abs(y * G - p["cy"]) - (p["hh"] - min(p["hw"], p["hh"])), 0.0)
        return ex * ex + ey * ey <= r * r

    def _prepare(self, pads):
        NX, NY = self.NX, self.NY
        names = sorted({p["net"] for p in pads if p["net"]})
        self.nid = {n: i + 1 for i, n in enumerate(names)}
        groups = sorted({self.group_of(n) for n in names})
        self.gid = {g: i + 1 for i, g in enumerate(groups)}
        self.thin = np.zeros((2, NX, NY), np.int32); self.widem = np.zeros((2, NX, NY), np.int32)
        self.viam = np.zeros((2, NX, NY), np.int32); self.padm = np.zeros((2, NX, NY), np.int32)
        self.padok = np.zeros((2, NX, NY), np.int32)
        self.grp = np.zeros((2, NX, NY), np.int32); self.lane = np.zeros((2, NX, NY), np.int32)
        self.thru = np.zeros((NX, NY), np.int32)
        e = int((EDGE + 0.3) / G) + 1
        for arr in (self.thin, self.widem, self.viam):
            for lay in (0, 1):
                a = arr[lay]
                a[:e, :] = MULTI; a[-e:, :] = MULTI; a[:, :e] = MULTI; a[:, -e:] = MULTI
                for x0, y0, x1, y1 in self.strips:
                    a[max(0, int((x0 - 0.35) / G)):int((x1 + 0.35) / G) + 2, max(0, int((y0 - 0.35) / G)):int((y1 + 0.35) / G) + 2] = MULTI
        for x, y in self.holes:
            for lay in (0, 1):
                self._stamp_rect(lay, x, y, 2.6, 2.6, MULTI, 0, 0)
        for p in pads:
            net = self.nid.get(p["net"], MULTI)
            g = self.group_of(p["net"]) if p["net"] else None
            grp = self.gid[g] if g else MULTI
            gcl = self._gcl(g, smd=not p["through"]) if g else 0.0
            for lay in ((0, 1) if p["through"] else (0,)):
                if p["npth"]:
                    self._stamp_rect(lay, p["cx"], p["cy"], p["hw"] + 0.15, p["hh"] + 0.15, MULTI, 0, 0)
                    continue
                self._stamp_rect(lay, p["cx"], p["cy"], p["hw"], p["hh"], net, grp if net != MULTI else 0, gcl, p["round"])
                if net == MULTI:
                    continue
                x0 = int(math.ceil((p["cx"] - p["hw"] + 0.04) / G)); x1 = int(math.floor((p["cx"] + p["hw"] - 0.04) / G))
                y0 = int(math.ceil((p["cy"] - p["hh"] + 0.04) / G)); y1 = int(math.floor((p["cy"] + p["hh"] - 0.04) / G))
                found = []
                for x in range(max(0, x0), min(NX - 1, x1) + 1):
                    for y in range(max(0, y0), min(NY - 1, y1) + 1):
                        if self._inside(p, x, y):
                            self.padm[lay, x, y] = net
                            if p["through"]:
                                self.thru[x, y] = net
                            found.append((self._depth(p, x, y), x, y))
                # a track may start only from cells far enough inside the pad that it does not stick out of it
                need = (W_WIDE if self.wide(p["net"]) else W_THIN) / 2 - SLOP
                while found and not any(d >= need for d, _, _ in found):
                    need -= 0.05
                for d, x, y in found:
                    if d >= need:
                        self.padok[lay, x, y] = net
                        p.setdefault("cells", []).append(lay * NX * NY + x * NY + y)
        # four-sided fine-pitch chips get a drawn fan-out instead of lanes (see _fanout)
        quad = {}
        if self.quad_fanout:
            byref = {}
            for p in pads:
                if not p["through"] and min(p["hw"], p["hh"]) < 0.35:
                    byref.setdefault(p["ref"], []).append(p)
            for ref, ps in byref.items():
                if len(ps) >= 32 and len({(p["hw"] > p["hh"], (p["cx"] > p["fcx"]) if p["hw"] > p["hh"] else (p["cy"] > p["fcy"])) for p in ps}) == 4:
                    quad[ref] = ps
        inward = {id(p) for ps in quad.values() for p in ps}
        # escape lanes in front of fine-pitch pads
        for p in pads:
            if not p["net"] or p["through"] or min(p["hw"], p["hh"]) >= 0.35 or id(p) in inward:
                continue
            net = self.nid[p["net"]]
            for step in range(0, int(LANE / G) + 1):
                # rounded towards the pad, so that the lane joins the pad without a gap when the pad edge is off the grid
                if p["hw"] > p["hh"]:
                    sg = math.copysign(1.0, p["cx"] - p["fcx"]); x = p["cx"] + sg * (p["hw"] + step * G)
                    ix, iy = int(math.floor(x / G + 1e-6) if sg > 0 else math.ceil(x / G - 1e-6)), int(round(p["cy"] / G))
                else:
                    sg = math.copysign(1.0, p["cy"] - p["fcy"]); y = p["cy"] + sg * (p["hh"] + step * G)
                    ix, iy = int(round(p["cx"] / G)), int(math.floor(y / G + 1e-6) if sg > 0 else math.ceil(y / G - 1e-6))
                if 0 <= ix < NX and 0 <= iy < NY and self.lane[0, ix, iy] == 0:
                    self.lane[0, ix, iy] = net
                    for arr in (self.thin, self.widem):
                        if arr[0, ix, iy] == 0:
                            arr[0, ix, iy] = net
        for x0, y0, x1, y1 in self.novias:
            self.viam[:, max(0, int(x0 / G)):int(x1 / G) + 1, max(0, int(y0 / G)):int(y1 / G) + 1] = MULTI
        # a via of another net may not sit beside a reserved escape lane
        for net in np.unique(self.lane[0]):
            if net == 0:
                continue
            m = self._grow(self.lane[0] == net, W_WIDE / 2 + CL + VIA_D / 2 + SLOP)
            for lay in (0, 1):
                reg = self.viam[lay]
                free = m & (reg == 0); clash = m & (reg != 0) & (reg != net)
                reg[free] = net; reg[clash] = MULTI
        # passing close to a pad costs more, so that long tracks do not cut a pad off from its neighbours
        self.pen = np.ones((2, NX, NY), np.float32)
        for lay in (0, 1):
            self.pen[lay][self._grow(self.padm[lay] != 0, 1.2)] = 4.0
        self.penflat = self.pen.ravel()
        # copper areas on the outer layers are obstacles for other nets; on any layer they connect their own net
        self.zcells = {}           # net -> list of flat cells on the outer layers that are part of an area
        self.dropmask = {}         # net -> cells where a via reaches an inner-layer area of that net
        self.zmasks = []
        for z in self.zones:
            m = self._mask(z["pts"])
            z["mask"] = m
            g = self.group_of(z["net"])
            if z["layer"] in ("F", "B"):
                lay = 0 if z["layer"] == "F" else 1
                if z["hard"]:
                    self._stamp_mask(lay, m, self.nid[z["net"]], self.gid[g], self._gcl(g))
                    inner = self._shrink(m, 0.5)
                    xs, ys = np.nonzero(inner)
                    self.zcells.setdefault(z["net"], []).extend((lay * NX * NY + xs * NY + ys).tolist())
            else:
                d = self.dropmask.setdefault(z["net"], np.zeros((NX, NY), bool))
                d |= self._shrink(m, 0.6)
        self.tracks, self.vias = [], []
        for ps in quad.values():
            self._fanout(ps)
            # round the fan-out, track length costs more: tracks that only pass by keep their distance and leave a
            # channel free for the tracks that start here
            cx0 = sum(p["cx"] for p in ps) / len(ps); cy0 = sum(p["cy"] for p in ps) / len(ps)
            r = max(max(abs(p["cx"] - cx0) + p["hw"], abs(p["cy"] - cy0) + p["hh"]) for p in ps) + FAN_R + BAND
            self.pen[:, max(0, int((cx0 - r) / G)):int((cx0 + r) / G) + 1, max(0, int((cy0 - r) / G)):int((cy0 + r) / G) + 1] = BANDCOST
        self.penflat = self.pen.ravel()

    def _fanout(self, ps):
        """Draw the escape of a four-sided fine-pitch chip. Every second pin of a side drops through a via under the
        chip and leaves on the bottom layer; the others leave on the top layer. Both sets spread from the pin pitch to
        0.75 mm and end in two staggered rows of vias, from where the router carries on with either layer.
        Supply pins that have a plane get a via of their own next to the chip instead."""
        NX, NY = self.NX, self.NY
        cx0 = sum(p["cx"] for p in ps) / len(ps); cy0 = sum(p["cy"] for p in ps) / len(ps)
        sides = {}
        for p in ps:
            horiz = p["hw"] > p["hh"]
            out = (math.copysign(1, p["cx"] - cx0), 0) if horiz else (0, math.copysign(1, p["cy"] - cy0))
            sides.setdefault(out, []).append(p)
        for (ox, oy), sp in sides.items():
            sp.sort(key=lambda p: int(p["num"]))
            ax, ay = (0, 1) if ox else (1, 0)
            v = [(p["cy"] - cy0) if ox else (p["cx"] - cx0) for p in sp]
            sgn = math.copysign(1, v[-1] - v[0]); n = len(sp)
            rad = lambda p: abs((p["cx"] - cx0) if ox else (p["cy"] - cy0)); half = max(sp[0]["hw"], sp[0]["hh"])
            r_out, r_in = rad(sp[0]) + half, rad(sp[0]) - half
            RV = round((r_in - FANIN) / G) * G          # vias under the chip
            RA = math.ceil((r_out + 1.0) / G) * G        # where the spreading starts
            pos = lambda r, w: (cx0 + ox * r + ax * sgn * w, cy0 + oy * r + ay * sgn * w)
            under = lambda k: k % 2 == 0 and 2 <= k <= n - 2
            plane = lambda p: p["net"] in self.dropmask
            used = lambda k: bool(sp[k]["net"]) and not sp[k]["net"].startswith("unconnected-")
            special = lambda k: used(k) and plane(sp[k]) and not under(k) and k in (0, n - 1)
            fans = lambda k: 0 <= k < n and used(k) and not under(k) and not special(k)
            for k, p in enumerate(sp):
                if not p["net"] or p["net"].startswith("unconnected-"):
                    continue
                name = p["net"]; net = self.nid[name]; g = self.group_of(name); grp = self.gid[g]; gcl = self._gcl(g)
                w = sgn * v[k]

                def line(lay, pts):
                    for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
                        self.tracks.append((lay, xa, ya, xb, yb, W_THIN, name))
                        m = max(1, int(math.hypot(xb - xa, yb - ya) / (G / 2)))
                        for i in range(m + 1):
                            self._stamp_rect(lay, xa + (xb - xa) * i / m, ya + (yb - ya) * i / m, W_THIN / 2, W_THIN / 2, net, grp, gcl, True)

                def via(x, y):
                    self._via(x, y, name, net, grp, gcl)
                    ix, iy = int(round(x / G)), int(round(y / G))
                    self.thru[ix, iy] = net
                    for lay in (0, 1):
                        self.padok[lay, ix, iy] = net
                    p["cells"] = [ix * NY + iy, NX * NY + ix * NY + iy]
                    p["preconn"] = plane(p) and bool(self.dropmask[name][ix, iy])

                if special(k):                           # corner supply pin: a via just past the end of the pin row
                    e = -0.75 if k == 0 else 0.75
                    line(0, [pos(r_out - 0.15, w), pos(RA - 0.75, w), pos(RA, w + e)]); via(*pos(RA, w + e))
                    continue
                lay = 0
                start = r_out - 0.15
                if under(k):
                    line(0, [pos(r_in + 0.15, w), pos(RV, w)]); via(*pos(RV, w))
                    if p["preconn"]:
                        continue
                    lay, start = 1, RV
                w2 = 1.5 * w - 0.125; d = w2 - w
                a = RA
                if lay == 0 and fans(k + (1 if d < 0 else -1)) and d != 0:
                    a -= 0.25                            # two neighbours on the top layer: the outer one turns first
                pts = [pos(start, w), pos(a, w)]
                if d:
                    pts.append(pos(a + abs(d), w2))
                rv = RA + 2.5 + (k % 2)
                pts.append(pos(rv, w2))
                line(lay, pts); via(*pos(rv, w2))

    def _connected(self, p):
        """True if a copper area already connects this pad to its net."""
        if p.get("preconn"):
            return True
        ix, iy = int(round(p["cx"] / G)), int(round(p["cy"] / G))
        if not (0 <= ix < self.NX and 0 <= iy < self.NY):
            return False
        for z in self.zones:
            if z["net"] != p["net"] or not z["hard"] and z["layer"] in ("F", "B"):
                continue
            if not z["mask"][ix, iy]:
                continue
            if p["through"] or z["layer"] == "F":
                return True
        return False

    def _arrays(self, name, wide):
        net = self.nid[name]; g = self.gid[self.group_of(name)]
        own = self.widem if wide else self.thin
        okg = (self.grp == 0) | (self.grp == g)
        passable = (((own == 0) | (own == net)) & okg) | (self.padok == net) | (self.lane == net)
        vm = ((self.viam == 0) | (self.viam == net)) & okg
        viaok = vm[0] & vm[1] & passable[0] & passable[1] & (self.padm[0] == 0) & (self.padm[1] == 0)
        thru = self.thru == net
        return passable.astype(np.uint8).ravel(), viaok.astype(np.uint8).ravel(), thru.astype(np.uint8).ravel()

    def _commit(self, name, path, dropped, w):
        NX, NY = self.NX, self.NY
        net = self.nid[name]; g = self.group_of(name); grp = self.gid[g]; gcl = self._gcl(g)
        pts = [(i // (NX * NY), (i % (NX * NY)) // NY, i % NY) for i in path]
        for a, b in zip(pts, pts[1:]):
            if a[0] != b[0]:
                if not self.thru[a[1], a[2]] == net:
                    self._via(a[1] * G, a[2] * G, name, net, grp, gcl)
            else:
                self.tracks.append((a[0], a[1] * G, a[2] * G, b[1] * G, b[2] * G, w, name))
        if dropped:
            self._via(pts[0][1] * G, pts[0][2] * G, name, net, grp, gcl)
        for lay, x, y in pts:
            self._stamp_rect(lay, x * G, y * G, w / 2, w / 2, net, grp, gcl, True)

    def _via(self, x, y, name, net, grp, gcl):
        self.vias.append((x, y, name))
        for lay in (0, 1):
            self._stamp_rect(lay, x, y, VIA_D / 2, VIA_D / 2, net, grp, gcl, True)
        # no second via, of any net, with its hole closer than 0.5 mm to this one
        k = int(0.9 / G) + 1; ix, iy = int(round(x / G)), int(round(y / G))
        for dx in range(-k, k + 1):
            for dy in range(-k, k + 1):
                if (dx * dx + dy * dy) * G * G < 0.85 * 0.85 and 0 <= ix + dx < self.NX and 0 <= iy + dy < self.NY:
                    self.viam[:, ix + dx, iy + dy] = MULTI

    def _route_once(self, pads, order_hint, extra_drops):
        NX, NY = self.NX, self.NY
        self._prepare(pads)                  # also starts the track and via lists
        by_net = {}
        for p in pads:
            if p["net"] and not p["npth"] and "cells" in p:
                by_net.setdefault(p["net"], []).append(p)

        def span(ps):
            return (max(p["cx"] for p in ps) - min(p["cx"] for p in ps)) + (max(p["cy"] for p in ps) - min(p["cy"] for p in ps))
        fine = lambda n: not any(min(p["hw"], p["hh"]) < 0.35 and not p["through"] for p in by_net[n])
        has_area = lambda n: n in self.zcells or n in self.dropmask
        order = sorted((n for n in by_net if len(by_net[n]) > 1 or has_area(n)),
                       key=lambda n: (has_area(n), fine(n) if self.fine_first else 0, span(by_net[n])))
        if order_hint:
            order = [n for n in order_hint if n in order] + [n for n in order if n not in order_hint]
        failed = []
        self.last_order = list(order)
        for name in order:
            ps = by_net[name]
            wide = self.wide(name); w = W_WIDE if wide else W_THIN
            done = [p for p in ps if self._connected(p)]
            rest = [p for p in ps if not self._connected(p)]
            tree = list(self.zcells.get(name, []))
            for p in done:
                tree.extend(p["cells"])
            drop = self.dropmask.get(name)
            dropflat = drop.astype(np.uint8).ravel() if drop is not None else np.zeros(NX * NY, np.uint8)
            if not tree and drop is None:
                first = rest.pop(0); tree = list(first["cells"]); done.append(first)
            while rest:
                if done:
                    nxt = min(rest, key=lambda p: min(abs(p["cx"] - q["cx"]) + abs(p["cy"] - q["cy"]) for q in done))
                else:
                    nxt = rest[0]
                rest.remove(nxt)
                passable, viaok, thru = self._arrays(name, wide)
                # search from the pad towards the rest of the net (or a place to drop to its plane)
                target = np.zeros(2 * NX * NY, np.uint8)
                if tree:
                    target[np.array(tree, np.int64)] = 1
                tx, ty = int(round(nxt["cx"] / G)), int(round(nxt["cy"] / G))
                if done:
                    q = min(done, key=lambda q: abs(nxt["cx"] - q["cx"]) + abs(nxt["cy"] - q["cy"]))
                    tx, ty = int(round(q["cx"] / G)), int(round(q["cy"] / G))
                hw = 0.0 if (drop is not None or name in self.zcells) else 1.0
                reps = 1 + (extra_drops.get(nxt["ref"], 0) if drop is not None and not nxt["through"] else 0)
                ok = False
                df = dropflat.copy() if reps > 1 else dropflat
                for rep in range(reps):
                    end, dropped, prev = astar(passable, viaok, thru, np.array(nxt["cells"], np.int64), target, df,
                                               tx, ty, NX, NY, 14.0, hw, self.penflat, np.zeros(NX * NY, np.float32))
                    if end < 0:
                        break
                    ok = True
                    path = [end]
                    while prev[path[-1]] >= 0:
                        path.append(int(prev[path[-1]]))
                    self._commit(name, path, dropped, w)
                    if dropped and reps > 1:           # the next drop of this pad goes somewhere else
                        ex, ey = (end % (NX * NY)) // NY, end % NY
                        d2 = df.reshape(NX, NY); k = int(1.0 / G)
                        d2[max(0, ex - k):ex + k + 1, max(0, ey - k):ey + k + 1] = 0
                    if rep + 1 < reps:
                        passable, viaok, thru = self._arrays(name, wide)
                        target[:] = 0            # further connections of this pad must be new drops
                    else:
                        tree.extend(path)
                if not ok:
                    failed.append((name, nxt["ref"], nxt["num"]))
                    continue
                tree.extend(nxt["cells"]); done.append(nxt)
        return failed

    def route(self, attempts=30, extra_drops=None, seed=1):
        """Route everything. extra_drops: ref -> number of extra vias per pad to an inner-layer area."""
        random.seed(seed)
        pads = self._pads()
        self._padlist = pads
        hint, best = None, None
        for attempt in range(attempts):
            for p in pads:
                p.pop("cells", None)
            failed = self._route_once(pads, hint, extra_drops or {})
            print(f"pass {attempt + 1}: {len(self.tracks)} track steps, {len(self.vias)} vias, not made: {failed}", flush=True)
            if best is None or len(failed) < len(best[2]):
                best = (list(self.tracks), list(self.vias), failed)
            if not failed:
                break
            # the nets that failed go to the front next time; the others keep their order
            head = list(dict.fromkeys(f[0] for f in failed))
            if attempt % 8 == 7:
                random.shuffle(head)
            hint = head + [n for n in self.last_order if n not in head]
        self.tracks, self.vias, self.failed = best
        return not self.failed

    # ---- routing by negotiation -------------------------------------------------------------------
    # The plain route() above lays nets one after another and never moves a track once laid. On a dense board the
    # early tracks box later pins in. Here every net may at first cross the others at a price; the price of a
    # contested spot rises each round, and the nets involved are laid again, until no two nets share a spot.
    def _disc(self, r):
        if r not in self._discs:
            k = int(r / G) + 1
            self._discs[r] = np.array([dx * self.NY + dy for dx in range(-k, k + 1) for dy in range(-k, k + 1)
                                       if (dx * dx + dy * dy) * G * G < r * r], np.int64)
        return self._discs[r]

    def _soft_stamp(self, route, sign):
        plane = self.NX * self.NY; w = route["w"]; net = self.nid[route["name"]]
        cells = np.array(route["cells"], np.int64); vias = np.array(route["vias"], np.int64)
        for arr, e in ((self.sThin, W_THIN / 2), (self.sWide, W_WIDE / 2), (self.sVia, VIA_D / 2)):
            if len(cells):
                np.add.at(arr, (cells[:, None] + self._disc(round(w / 2 + CL + e + SLOP, 3))[None, :]).ravel(), sign)
            if len(vias):
                offs = self._disc(round(max(VIA_D / 2 + CL + e + SLOP, 0.9 if arr is self.sVia else 0), 3))
                for lay in (0, 1):
                    np.add.at(arr, (vias[:, None] + lay * plane + offs[None, :]).ravel(), sign)
        both = np.concatenate([cells, vias, vias + plane]) if len(vias) else cells
        if sign > 0:
            self.own[both] = net
        else:
            self.own[both[self.own[both] == net]] = 0

    def _soft_net(self, name, ps, price, hard=False):
        """Lay one net over the fixed obstacles. Other nets' tracks cost 'price' per step to cross (hard: cannot be crossed)."""
        NX, NY = self.NX, self.NY; plane = NX * NY
        wide = self.wide(name); w = W_WIDE if wide else W_THIN; net = self.nid[name]
        passable, viaok, thru = self._arrays(name, wide)
        mine = (self.padok.ravel() == net)
        occ = ((self.sWide if wide else self.sThin) > 0) & ~mine
        sv = ((self.sVia[:plane] > 0) | (self.sVia[plane:] > 0)) & ~(self.thru.ravel() == net)
        if hard:
            passable = passable & ~occ; viaok = viaok & ~sv
            cost = self.penflat; viapen = np.zeros(plane, np.float32)
        else:
            cost = (self.penflat + self.hist + np.float32(price) * occ).astype(np.float32)
            viapen = (self.histV + np.float32(4 * price) * sv).astype(np.float32)
        viaok = viaok.copy()
        drop = self.dropmask.get(name)
        dropflat = (drop.ravel() & ~sv).astype(np.uint8) if drop is not None else np.zeros(plane, np.uint8)
        route = dict(name=name, w=w, cells=[], vias=[], segs=[], fails=[])
        done = [p for p in ps if self._connected(p)]
        rest = [p for p in ps if not self._connected(p)]
        tree = list(self.zcells.get(name, []))
        for p in done:
            tree.extend(p["cells"])
        if not tree and drop is None:
            first = rest.pop(0); tree = list(first["cells"]); done.append(first)
        while rest:
            nxt = min(rest, key=lambda p: min(abs(p["cx"] - q["cx"]) + abs(p["cy"] - q["cy"]) for q in done)) if done else rest[0]
            rest.remove(nxt)
            target = np.zeros(2 * plane, np.uint8)
            if tree:
                target[np.array(tree, np.int64)] = 1
            tx, ty = int(round(nxt["cx"] / G)), int(round(nxt["cy"] / G))
            if done:
                q = min(done, key=lambda q: abs(nxt["cx"] - q["cx"]) + abs(nxt["cy"] - q["cy"]))
                tx, ty = int(round(q["cx"] / G)), int(round(q["cy"] / G))
            hw = 0.0 if (drop is not None or name in self.zcells) else 1.0
            end, dropped, prev = astar(passable, viaok, thru, np.array(nxt["cells"], np.int64), target, dropflat,
                                       tx, ty, NX, NY, 14.0, hw, cost, viapen)
            if end < 0:
                route["fails"].append((name, nxt["ref"], nxt["num"])); continue
            path = [end]
            while prev[path[-1]] >= 0:
                path.append(int(prev[path[-1]]))
            pts = [(i // plane, (i % plane) // NY, i % NY) for i in path]
            newvias = []
            for a, b in zip(pts, pts[1:]):
                if a[0] != b[0]:
                    if not thru[a[1] * NY + a[2]]:
                        newvias.append(a[1] * NY + a[2])
                else:
                    route["segs"].append((a[0], a[1] * G, a[2] * G, b[1] * G, b[2] * G, w, name))
            if dropped:
                newvias.append(pts[0][1] * NY + pts[0][2])
            for v in newvias:                             # no second via of this net right beside this one
                vm = viaok.reshape(NX, NY); x, y = v // NY, v % NY
                vm[max(0, x - 3):x + 4, max(0, y - 3):y + 4] = 0
            route["vias"].extend(newvias); route["cells"].extend(path)
            tree.extend(path); tree.extend(nxt["cells"]); done.append(nxt)
        cells = np.array(route["cells"], np.int64); vias = np.array(route["vias"], np.int64)
        oc = cells[occ[cells]] if len(cells) else cells
        ov = vias[sv[vias]] if len(vias) else vias
        victims = set()
        if len(oc) or len(ov):
            self.hist[oc] += self.hinc; self.histV[ov] += 4.0 * self.hinc
            near = self._disc(1.0)
            spots = np.concatenate([oc, ov, ov + plane])
            ids = np.unique(self.own[np.clip((spots[:, None] + near[None, :]).ravel(), 0, 2 * plane - 1)])
            victims = {int(i) for i in ids if i not in (0, net)}
        return route, bool(len(oc) or len(ov)), victims

    def route_negotiated(self, rounds=60, price=3.0, growth=1.3):
        import collections
        NX, NY = self.NX, self.NY; plane = NX * NY
        pads = self._pads(); self._padlist = pads
        self._prepare(pads)
        self._discs = {}
        self.sThin = np.zeros(2 * plane, np.int16); self.sWide = np.zeros(2 * plane, np.int16); self.sVia = np.zeros(2 * plane, np.int16)
        self.own = np.zeros(2 * plane, np.int32)
        self.hist = np.zeros(2 * plane, np.float32); self.histV = np.zeros(plane, np.float32)
        by_net = {}
        for p in pads:
            if p["net"] and not p["npth"] and "cells" in p:
                by_net.setdefault(p["net"], []).append(p)
        span = lambda ps: (max(p["cx"] for p in ps) - min(p["cx"] for p in ps)) + (max(p["cy"] for p in ps) - min(p["cy"] for p in ps))
        has_area = lambda n: n in self.zcells or n in self.dropmask
        order = sorted((n for n in by_net if len(by_net[n]) > 1 or has_area(n)), key=lambda n: (has_area(n), span(by_net[n])))
        name_of = {v: k for k, v in self.nid.items()}
        # nets of the small voltage groups go first and stay where they are laid: the others keep the group distance from them
        common = {}
        for g, c in collections.Counter(self.group_of(n) for n in order).most_common():
            common.setdefault(g[0], g)
        failed = []
        for name in [n for n in order if self.group_of(n) != common[self.group_of(n)[0]]]:
            self.hinc = 0.0
            r, _, _ = self._soft_net(name, by_net[name], 0.0, hard=True)
            failed += r["fails"]
            net = self.nid[name]; g = self.group_of(name); grp = self.gid[g]; gcl = self._gcl(g)
            self.tracks.extend(r["segs"])
            for i in r["cells"]:
                self._stamp_rect(i // plane, ((i % plane) // NY) * G, (i % NY) * G, r["w"] / 2, r["w"] / 2, net, grp, gcl, True)
            for v in r["vias"]:
                self._via((v // NY) * G, (v % NY) * G, name, net, grp, gcl)
            order.remove(name)
        routes = {}; dirty = list(order)
        for rnd in range(rounds):
            again = set()
            for name in dirty:
                if name in routes:
                    self._soft_stamp(routes[name], -1)
                self.hinc = 0.5 + 0.1 * price
                r, clash, victims = self._soft_net(name, by_net[name], price)
                routes[name] = r; self._soft_stamp(r, +1)
                if clash:
                    again.add(name); again |= {name_of[v] for v in victims}
            nopath = sum(len(r["fails"]) for r in routes.values())
            print(f"round {rnd + 1}: {len(dirty)} nets laid, {len(again)} still share a spot with another net, {nopath} connections without any path", flush=True)
            if not again:
                break
            dirty = [n for n in order if n in again]
            price = min(price * growth, 400.0)
        else:
            # out of rounds: say where the disputes are
            spots = []
            for name in dirty:
                r = routes[name]; self._soft_stamp(r, -1)
                occ = (self.sWide if r["w"] > W_THIN else self.sThin) > 0
                mine = self.padok.ravel() == self.nid[name]
                c = np.array(r["cells"], np.int64); c = c[occ[c] & ~mine[c]] if len(c) else c
                self._soft_stamp(r, +1)
                if len(c):
                    spots.append((name, len(c), int(c[0] // plane), round(float(((c % plane) // NY).mean()) * G, 1), round(float((c % NY).mean()) * G, 1)))
            print("disputes (net, steps, layer, x, y):", spots, flush=True)
            # the nets still in dispute are laid once more, this time not allowed to cross anything
            for name in dirty:
                self._soft_stamp(routes[name], -1)
            for name in dirty:
                r, _, _ = self._soft_net(name, by_net[name], 0.0, hard=True)
                routes[name] = r; self._soft_stamp(r, +1)
        for r in routes.values():
            self.tracks.extend(r["segs"]); failed += r["fails"]
            self.vias.extend(((v // NY) * G, (v % NY) * G, r["name"]) for v in r["vias"])
        # a fan-out via that ended up with tracks on one layer only, and no plane, is not needed
        ends = collections.Counter()
        for lay, xa, ya, xb, yb, w, name in self.tracks:
            ends[(round(xa, 3), round(ya, 3), lay)] += 1; ends[(round(xb, 3), round(yb, 3), lay)] += 1
        self.vias = [(x, y, name) for x, y, name in self.vias
                     if name in self.dropmask or (ends[(round(x, 3), round(y, 3), 0)] and ends[(round(x, 3), round(y, 3), 1)])]
        self.failed = failed
        print(f"routing: {len(self.tracks)} track steps, {len(self.vias)} vias, not made: {failed}", flush=True)
        return not failed

    def plot(self, out, win=None, scale=14):
        """Working picture of the routing: pads coloured by voltage group, tracks, areas, unmade connections in red."""
        import matplotlib; matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from matplotlib.patches import Rectangle, Polygon, Circle
        x0, y0, x1, y1 = win or (0, 0, self.W, self.H)
        fig, ax = plt.subplots(figsize=((x1 - x0) * scale / 100, (y1 - y0) * scale / 100), dpi=100)
        cols = plt.cm.tab10.colors
        gcol = {g: cols[i % 10] for i, g in enumerate(sorted(self.gid))}
        for z in self.zones:
            if z["layer"] in ("F", "B"):
                ax.add_patch(Polygon(z["pts"], closed=True, fc=gcol[self.group_of(z["net"])], alpha=0.12 if z["layer"] == "B" else 0.25, ec="none"))
        for lay, xa, ya, xb, yb, w, name in self.tracks:
            ax.plot([xa, xb], [ya, yb], color=gcol[self.group_of(name)], lw=max(1.0, w * scale * 0.72), alpha=0.9 if lay == 0 else 0.45,
                    ls="-" if lay == 0 else (0, (2, 1)), solid_capstyle="round")
        for x, y, name in self.vias:
            ax.add_patch(Circle((x, y), VIA_D / 2, fc="k", ec="none"))
        for p in self._padlist:
            if not (x0 - 3 < p["cx"] < x1 + 3 and y0 - 3 < p["cy"] < y1 + 3):
                continue
            c = gcol.get(self.group_of(p["net"]), (0.6, 0.6, 0.6)) if p["net"] else (0.6, 0.6, 0.6)
            ax.add_patch(Rectangle((p["cx"] - p["hw"], p["cy"] - p["hh"]), 2 * p["hw"], 2 * p["hh"], fc=c, ec="k", lw=0.4))
            if (x1 - x0) < 80:
                ax.text(p["cx"], p["cy"], f'{p["ref"]}.{p["num"]}\n{p["net"].lstrip("/")}', fontsize=4.5, ha="center", va="center")
        for name, ref, num in self.failed:
            for p in self._padlist:
                if p["ref"] == ref and p["num"] == num:
                    ax.add_patch(Circle((p["cx"], p["cy"]), 0.9, fc="none", ec="red", lw=2))
        ax.set_xlim(x0, x1); ax.set_ylim(y1, y0); ax.set_aspect("equal"); ax.grid(True, lw=0.2)
        fig.tight_layout(); fig.savefig(out); plt.close(fig)

    # ---- writing and checking ---------------------------------------------------------------------
    @staticmethod
    def _merge(tracks):
        out = []
        for t in tracks:
            if out:
                o = out[-1]
                if o[0] == t[0] and o[5] == t[5] and o[6] == t[6] and abs(o[3] - t[1]) < 1e-9 and abs(o[4] - t[2]) < 1e-9:
                    d1 = (o[3] - o[1], o[4] - o[2]); d2 = (t[3] - t[1], t[4] - t[2])
                    if abs(d1[0] * d2[1] - d1[1] * d2[0]) < 1e-9 and d1[0] * d2[0] + d1[1] * d2[1] > 0:
                        out[-1] = (o[0], o[1], o[2], t[3], t[4], o[5], o[6]); continue
            out.append(t)
        return out

    def finish(self, rules_note=""):
        b = self.board
        ns = b.GetDesignSettings().m_NetSettings
        groups = sorted({self.group_of(n) for n in self.nets if n} - {"N_NONE"})
        for g in groups:
            nc = pcbnew.NETCLASS(g)
            nc.SetClearance(mm(CL)); nc.SetTrackWidth(mm(W_THIN)); nc.SetViaDiameter(mm(VIA_D)); nc.SetViaDrill(mm(VIA_DRILL))
            ns.SetNetclass(g, nc)
        for n in self.nets:
            if n and self.group_of(n) != "N_NONE":
                ns.SetNetclassPatternAssignment(n, self.group_of(n))
        layer = {0: pcbnew.F_Cu, 1: pcbnew.B_Cu}
        for lay, x1, y1, x2, y2, w, name in self._merge(self.tracks):
            t = pcbnew.PCB_TRACK(b)
            t.SetStart(P(x1, y1)); t.SetEnd(P(x2, y2)); t.SetWidth(mm(w)); t.SetLayer(layer[lay])
            t.SetNet(b.FindNet(name)); b.Add(t)
        for x, y, name in dict.fromkeys(self.vias):
            v = pcbnew.PCB_VIA(b)
            v.SetPosition(P(x, y)); v.SetWidth(pcbnew.F_Cu, mm(VIA_D)); v.SetDrill(mm(VIA_DRILL))
            v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetNet(b.FindNet(name)); b.Add(v)
        for ref in self.thermal_refs:
            for pad in self.fps[ref].Pads():
                pad.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_THERMAL)
        for i, zd in enumerate(self.zones):
            z = pcbnew.ZONE(b); z.SetLayer(LAYERS[zd["layer"]]); z.SetNet(b.FindNet(zd["net"]))
            z.SetLocalClearance(mm(0.3)); z.SetMinThickness(mm(0.25)); z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
            z.SetThermalReliefGap(mm(0.4)); z.SetThermalReliefSpokeWidth(mm(0.8))
            z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS); z.SetAssignedPriority(zd["prio"])
            o = z.Outline(); o.NewOutline()
            for x, y in zd["pts"]:
                o.Append(P(x, y).x, P(x, y).y)
            b.Add(z)
        self._silk()
        self._rules(groups, rules_note)
        out = os.path.join(self.here, self.name + ".kicad_pcb")
        b.SetFileName(out)
        pcbnew.SaveBoard(out, b)
        # fill the areas with the rule file in place, so that the fill keeps the group clearances
        b2 = pcbnew.LoadBoard(out)
        pcbnew.ZONE_FILLER(b2).Fill(b2.Zones())
        pcbnew.SaveBoard(out, b2)
        return self.check()

    def _silk(self):
        """Reference labels: 0.8 mm, put beside each part where there is room, hidden where there is none.
        Footprint outline strokes that would print over a pad or off the board are removed."""
        b = self.board
        box = lambda bb, m=0.0: (pcbnew.ToMM(bb.GetLeft()) - OX - m, pcbnew.ToMM(bb.GetTop()) - OY - m,
                                 pcbnew.ToMM(bb.GetRight()) - OX + m, pcbnew.ToMM(bb.GetBottom()) - OY + m)
        hit = lambda a, c: a[0] < c[2] and c[0] < a[2] and a[1] < c[3] and c[1] < a[3]
        pads = []
        for fp in b.GetFootprints():
            for pad in fp.Pads():
                pads.append((fp.GetReference(), box(pad.GetBoundingBox(), 0.2)))
        obst = [p[1] for p in pads]
        for x, y in self.holes:
            obst.append((x - 2.2, y - 2.2, x + 2.2, y + 2.2))
        for d in b.GetDrawings():
            if d.GetLayer() == pcbnew.F_SilkS:
                obst.append(box(d.GetBoundingBox(), 0.2))
        fps = list(b.GetFootprints())
        bodies = {}
        for fp in fps:
            strokes = []
            for g in list(fp.GraphicalItems()):
                if g.GetLayer() != pcbnew.F_SilkS:
                    continue
                gb = box(g.GetBoundingBox())
                strokes.append(gb)
                off = gb[0] < 0.5 or gb[1] < 0.5 or gb[2] > self.W - 0.5 or gb[3] > self.H - 0.5
                thin = min(gb[2] - gb[0], gb[3] - gb[1]) < 0.6
                over = thin and any(hit(gb, pb) for ref, pb in pads if ref != fp.GetReference())
                if off or over:
                    fp.Remove(g)
            bb = box(fp.GetBoundingBox(False, False) if hasattr(fp, "GetBoundingBox") else fp.GetBoundingBox())
            bodies[fp.GetReference()] = bb
            if max(bb[2] - bb[0], bb[3] - bb[1]) <= 12.0:
                obst.append(bb)
            else:                                   # a large part: only its outline and printed strokes are in the way
                obst += [(g[0] - 0.2, g[1] - 0.2, g[2] + 0.2, g[3] + 0.2) for g in strokes if min(g[2] - g[0], g[3] - g[1]) < 0.6]
                t = 0.3
                obst += [(bb[0] - t, bb[1] - t, bb[2] + t, bb[1] + t), (bb[0] - t, bb[3] - t, bb[2] + t, bb[3] + t),
                         (bb[0] - t, bb[1] - t, bb[0] + t, bb[3] + t), (bb[2] - t, bb[1] - t, bb[2] + t, bb[3] + t)]
        hidden = []
        for fp in sorted(fps, key=lambda f: -bodies[f.GetReference()][2] + bodies[f.GetReference()][0]):
            ref = fp.GetReference(); r = fp.Reference(); bb = bodies[ref]
            fp.Value().SetVisible(False)
            if ref.startswith("H") and ref[1:].isdigit():
                continue
            r.SetLayer(pcbnew.F_SilkS)
            r.SetTextSize(pcbnew.VECTOR2I(mm(0.8), mm(0.8))); r.SetTextThickness(mm(0.12))
            r.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER); r.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER)
            tw, th = 0.72 * len(ref) + 0.3, 1.1
            cx, cy = (bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2
            cands = []
            if max(bb[2] - bb[0], bb[3] - bb[1]) > 12.0:
                cands += [(cx, cy, 0), (cx, bb[1] + 2.0, 0), (cx, bb[3] - 2.0, 0)]
            for gap in (0.25, 0.7, 1.3):
                cands += [(cx, bb[1] - gap - th / 2, 0), (cx, bb[3] + gap + th / 2, 0),
                          (bb[2] + gap + tw / 2, cy, 0), (bb[0] - gap - tw / 2, cy, 0),
                          (bb[2] + gap + th / 2, cy, 90), (bb[0] - gap - th / 2, cy, 90)]
            for x, y, rot in cands:
                w2, h2 = (tw / 2, th / 2) if rot == 0 else (th / 2, tw / 2)
                rect = (x - w2, y - h2, x + w2, y + h2)
                if rect[0] < 0.7 or rect[1] < 0.7 or rect[2] > self.W - 0.7 or rect[3] > self.H - 0.7:
                    continue
                if any(x0 - 0.3 < x < x1 + 0.3 for x0, y0, x1, y1 in self.strips):
                    pass
                if any(hit(rect, o) for o in obst):
                    continue
                r.SetPosition(P(x, y)); r.SetTextAngleDegrees(rot); r.SetVisible(True)
                obst.append(rect)
                break
            else:
                r.SetVisible(False); hidden.append(ref)
        self.hidden_refs = hidden
        print(f"silkscreen: {len(hidden)} reference labels hidden for lack of room")

    def _rules(self, groups, note):
        lines = ["(version 1)", "# Written by make_pcb.py. " + note,
                 "# Net classes are voltage groups. The first letter is the side of the isolation barrier."]
        doms = sorted({g[0] for g in groups})
        for d in doms:
            big, small = self.clear_dom.get(d, (0, 0))
            if big <= 0:
                continue
            lines += [f'(rule "groups on side {d}"',
                      f'\t(condition "A.NetClass != B.NetClass && A.NetClass == \'{d}_*\' && B.NetClass == \'{d}_*\'")',
                      f'\t(constraint clearance (min {big}mm)))',
                      f'(rule "groups on side {d}, at a surface-mount pad"',
                      f'\t(condition "A.NetClass != B.NetClass && A.NetClass == \'{d}_*\' && B.NetClass == \'{d}_*\' && (A.Pad_Type == \'SMD\' || B.Pad_Type == \'SMD\')")',
                      f'\t(constraint clearance (min {small}mm)))']
        for i, a in enumerate(doms):
            for c in doms[i + 1:]:
                lines += [f'(rule "isolation barrier {a} to {c}"',
                          f'\t(condition "(A.NetClass == \'{a}_*\' && B.NetClass == \'{c}_*\') || (A.NetClass == \'{c}_*\' && B.NetClass == \'{a}_*\')")',
                          f'\t(constraint clearance (min {self.barrier_mm}mm)))']
        open(os.path.join(self.here, self.name + ".kicad_dru"), "w").write("\n".join(lines) + "\n")

    def check(self, quiet=False):
        rep = os.path.join(self.build, "drc.json")
        subprocess.run(["kicad-cli", "pcb", "drc", "--schematic-parity", "--severity-all", "--format", "json", "-o", rep,
                        os.path.join(self.here, self.name + ".kicad_pcb")], capture_output=True)
        d = json.load(open(rep))
        kinds = {}
        for v in d["violations"]:
            kinds.setdefault((v["severity"], v["type"]), []).append(v)
        # footprints whose outline strokes were trimmed on the board differ from the library on purpose
        accepted = [v for v in d["violations"] if v["type"] == "lib_footprint_mismatch"]
        real = [v for v in d["violations"] if v["type"] != "lib_footprint_mismatch"]
        self.clean = not real and not d["unconnected_items"] and not d.get("schematic_parity", [])
        print(f"design rules: {len(real)} violations, {len(d['unconnected_items'])} unconnected, "
              f"{len(d.get('schematic_parity', []))} differences from the schematic"
              f" ({len(accepted)} footprints differ from the library after trimming their outlines: accepted)")
        if not quiet:
            for (sev, typ), vs in sorted(kinds.items()):
                print(f"  {sev} {typ} x{len(vs)}")
                for v in vs[:5]:
                    print("      ", v["description"][:90], "|", "; ".join(i["description"][:60] for i in v["items"]))
            for u in d["unconnected_items"][:12]:
                print("   unconnected:", "; ".join(i["description"][:70] for i in u["items"]))
            for u in d.get("schematic_parity", [])[:8]:
                print("   parity:", u["description"][:100], "|", "; ".join(i["description"][:60] for i in u["items"]))
        return d

    def render(self, out, side="top"):
        subprocess.run(["kicad-cli", "pcb", "render", "--side", side, "--quality", "basic", "-w", "2400", "-h", "1400",
                        "-o", out, os.path.join(self.here, self.name + ".kicad_pcb")], capture_output=True)
