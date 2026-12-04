#!/usr/bin/env python3
"""Route the battery module board: a plain two-layer maze router on a 0.25 mm grid.

Reads build/battery-module-unrouted.kicad_pcb, writes battery-module.kicad_pcb with tracks,
vias and ground fills. KiCad's own design-rule check is the judge of the result; see check_pcb.sh.

Run:  python3 route_pcb.py       (needs KiCad 9's Python module, numpy and numba)
"""
import os, sys, math, heapq
import numpy as np
from numba import njit
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
OX, OY, W, H = 50.0, 50.0, 150.0, 100.0
XB, KEEP = 122.0, 3.8
G = 0.25
NX, NY = int(round(W / G)) + 1, int(round(H / G)) + 1
CL = 0.2                       # clearance between different nets (mm)
W_THIN, W_WIDE = 0.25, 0.5
VIA_D, VIA_DRILL = 0.6, 0.3
EDGE = 0.5
LANE = 2.0                     # length of the escape lane kept in front of each fine-pitch pin (mm)
SLOP = 0.04                    # allowance for the grid when stamping tracks
WIDE_NETS = {f"/B{n}" for n in range(1, 9)} | {f"/BAL{n}" for n in range(1, 9)} | {"/VTOP"}
MULTI = -1

mm = pcbnew.FromMM


def P(x, y):
    return pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))


class Maps:
    """Three obstacle maps per layer: who blocks a thin track, a wide track, or a via at each grid point.
    0 = free, a net number = only that net may pass, -1 = nobody."""
    def __init__(self):
        self.thin = np.zeros((2, NX, NY), np.int32)
        self.wide = np.zeros((2, NX, NY), np.int32)
        self.via = np.zeros((2, NX, NY), np.int32)
        self.pad = np.zeros((2, NX, NY), np.int32)       # copper of a pad: its own net may always stand here
        self.xs = np.arange(NX) * G
        self.ys = np.arange(NY) * G

    def _claim(self, arr, layer, x0, x1, y0, y1, mask, net):
        reg = arr[layer, x0:x1, y0:y1]
        free = mask & (reg == 0)
        clash = mask & (reg != 0) & (reg != net)
        reg[free] = net
        reg[clash] = MULTI

    def rect(self, layer, cx, cy, hw, hh, net, extra=(0.0, 0.0, 0.0)):
        """A rectangular piece of copper of 'net' (use net=-1 for a no-go area)."""
        for arr, e in ((self.thin, CL + W_THIN / 2 + extra[0]), (self.wide, CL + W_WIDE / 2 + extra[1]),
                       (self.via, CL + VIA_D / 2 + extra[2])):
            x0 = max(0, int((cx - hw - e) / G)); x1 = min(NX, int((cx + hw + e) / G) + 2)
            y0 = max(0, int((cy - hh - e) / G)); y1 = min(NY, int((cy + hh + e) / G) + 2)
            if x0 >= x1 or y0 >= y1:
                continue
            dx = np.maximum(np.abs(self.xs[x0:x1] - cx) - hw, 0.0)[:, None]
            dy = np.maximum(np.abs(self.ys[y0:y1] - cy) - hh, 0.0)[None, :]
            mask = (dx * dx + dy * dy) < (e - 1e-6) ** 2
            self._claim(arr, layer, x0, x1, y0, y1, mask, net)

    def disc(self, layer, cx, cy, r_cu, net):
        """A round piece of copper of 'net' (a point on a track, or a via)."""
        for arr, e in ((self.thin, CL + W_THIN / 2), (self.wide, CL + W_WIDE / 2), (self.via, CL + VIA_D / 2)):
            r = r_cu + e + SLOP
            x0 = max(0, int((cx - r) / G)); x1 = min(NX, int((cx + r) / G) + 2)
            y0 = max(0, int((cy - r) / G)); y1 = min(NY, int((cy + r) / G) + 2)
            dx = (self.xs[x0:x1] - cx)[:, None]; dy = (self.ys[y0:y1] - cy)[None, :]
            mask = (dx * dx + dy * dy) < r * r
            self._claim(arr, layer, x0, x1, y0, y1, mask, net)


@njit(cache=True)
def astar(own, viamap, padmap, net, sources, target, tx, ty, nx, ny, via_cost):
    """Cheapest path from any source point to any target point. Arrays are flat: layer, x, y."""
    n = 2 * nx * ny
    dist = np.full(n, 1e18)
    prev = np.full(n, -1, np.int32)
    heap = [(0.0, 0)]
    heap.pop()
    for s in sources:
        dist[s] = 0.0
        x = (s % (nx * ny)) // ny; y = s % ny
        dx = abs(x - tx); dy = abs(y - ty)
        heapq.heappush(heap, (max(dx, dy) + 0.4142 * min(dx, dy), s))
    steps = ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1))
    while len(heap) > 0:
        f, i = heapq.heappop(heap)
        if target[i]:
            return i, prev
        d = dist[i]
        lay = i // (nx * ny); x = (i % (nx * ny)) // ny; y = i % ny
        dxh = abs(x - tx); dyh = abs(y - ty)
        if f > d + max(dxh, dyh) + 0.4142 * min(dxh, dyh) + 1e-9:
            continue
        base = lay * nx * ny
        for k in range(8):
            sx, sy = steps[k]
            x2 = x + sx; y2 = y + sy
            if x2 < 0 or y2 < 0 or x2 >= nx or y2 >= ny:
                continue
            j = base + x2 * ny + y2
            o = own[j]
            if not (o == 0 or o == net or padmap[j] == net):
                continue
            c = 1.0
            if k >= 4:
                a = base + x2 * ny + y; b = base + x * ny + y2
                if not ((own[a] == 0 or own[a] == net or padmap[a] == net) and
                        (own[b] == 0 or own[b] == net or padmap[b] == net)):
                    continue
                c = 1.4142
            nd = d + c
            if nd < dist[j]:
                dist[j] = nd; prev[j] = i
                dx = abs(x2 - tx); dy = abs(y2 - ty)
                heapq.heappush(heap, (nd + max(dx, dy) + 0.4142 * min(dx, dy), j))
        # change layer
        other = (1 - lay) * nx * ny + x * ny + y
        here = base + x * ny + y
        ok = (padmap[here] == net and padmap[other] == net) or \
             ((viamap[here] == 0 or viamap[here] == net) and (viamap[other] == 0 or viamap[other] == net)
              and (own[other] == 0 or own[other] == net))
        if ok:
            c = 0.0 if (padmap[here] == net and padmap[other] == net) else via_cost
            nd = d + c
            if nd < dist[other]:
                dist[other] = nd; prev[other] = i
                heapq.heappush(heap, (nd + max(dxh, dyh) + 0.4142 * min(dxh, dyh), other))
    return -1, prev


def load(path):
    board = pcbnew.LoadBoard(path)
    pads = []
    for fp in board.GetFootprints():
        fbb = fp.GetBoundingBox(False)
        fcx = pcbnew.ToMM(fbb.Centre().x) - OX; fcy = pcbnew.ToMM(fbb.Centre().y) - OY
        for pad in fp.Pads():
            bb = pad.GetBoundingBox()
            cx = pcbnew.ToMM(bb.Centre().x) - OX; cy = pcbnew.ToMM(bb.Centre().y) - OY
            hw = pcbnew.ToMM(bb.GetWidth()) / 2; hh = pcbnew.ToMM(bb.GetHeight()) / 2
            through = pad.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH)
            round_ = pad.GetShape(pcbnew.F_Cu) in (pcbnew.PAD_SHAPE_CIRCLE, pcbnew.PAD_SHAPE_OVAL)
            npth = pad.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH
            pads.append(dict(ref=fp.GetReference(), num=pad.GetNumber(), net=pad.GetNetname(), cx=cx, cy=cy, hw=hw, hh=hh, fcx=fcx, fcy=fcy,
                             through=through, npth=npth, round=round_, drill=pcbnew.ToMM(pad.GetDrillSize().x)))
    return board, pads


def route(board, pads, order_hint=None, verbose=True):
    names = sorted({p["net"] for p in pads if p["net"]})
    nid = {n: i + 1 for i, n in enumerate(names)}
    m = Maps()
    # fixed obstacles: board edge, barrier strip, holes, pads
    m.rect(0, W / 2, -5, W, 5 + EDGE, MULTI); m.rect(0, W / 2, H + 5, W, 5 + EDGE, MULTI)
    m.rect(0, -5, H / 2, 5 + EDGE, H, MULTI); m.rect(0, W + 5, H / 2, 5 + EDGE, H, MULTI)
    for lay in (0, 1):
        for arr in (m.thin, m.wide, m.via):
            a = arr[lay]
            e = int((EDGE + 0.3) / G) + 1
            a[:e, :] = MULTI; a[-e:, :] = MULTI; a[:, :e] = MULTI; a[:, -e:] = MULTI
            x0 = int((XB - KEEP - 0.35) / G); x1 = int((XB + KEEP + 0.35) / G) + 1
            a[x0:x1 + 1, :] = MULTI
    for x, y in ((4, 4), (W - 4, 4), (4, H - 4), (W - 4, H - 4)):
        for lay in (0, 1):
            m.rect(lay, x, y, 2.6, 2.6, MULTI)
    for p in pads:
        net = nid.get(p["net"], MULTI)
        layers = (0, 1) if p["through"] else (0,)
        for lay in layers:
            if p["npth"]:
                m.rect(lay, p["cx"], p["cy"], p["hw"] + 0.15, p["hh"] + 0.15, MULTI)
            else:
                m.rect(lay, p["cx"], p["cy"], p["hw"], p["hh"], net)
                if net != MULTI:
                    x0 = int(math.ceil((p["cx"] - p["hw"] + 0.04) / G)); x1 = int(math.floor((p["cx"] + p["hw"] - 0.04) / G))
                    y0 = int(math.ceil((p["cy"] - p["hh"] + 0.04) / G)); y1 = int(math.floor((p["cy"] + p["hh"] - 0.04) / G))
                    if not p["round"]:
                        m.pad[lay, x0:x1 + 1, y0:y1 + 1] = net
                    else:
                        for x in range(x0, x1 + 1):
                            for y in range(y0, y1 + 1):
                                r_ = min(p["hw"], p["hh"]) - 0.1
                                ex = max(abs(x * G - p["cx"]) - (p["hw"] - min(p["hw"], p["hh"])), 0.0)
                                ey = max(abs(y * G - p["cy"]) - (p["hh"] - min(p["hw"], p["hh"])), 0.0)
                                if ex * ex + ey * ey <= r_ * r_:
                                    m.pad[lay, x, y] = net
                    def inside(x, y):
                        if not p["round"]:
                            return True
                        r_ = min(p["hw"], p["hh"]) - 0.1          # round pads: stay well inside the circle
                        ex = max(abs(x * G - p["cx"]) - (p["hw"] - min(p["hw"], p["hh"])), 0.0)
                        ey = max(abs(y * G - p["cy"]) - (p["hh"] - min(p["hw"], p["hh"])), 0.0)
                        return ex * ex + ey * ey <= r_ * r_
                    p.setdefault("cells", []).extend(lay * NX * NY + x * NY + y for x in range(x0, x1 + 1)
                                                     for y in range(y0, y1 + 1) if inside(x, y))

    # escape lanes: the grid line running straight out of each fine-pitch pin is kept for that pin's own net,
    # so that a neighbour's track cannot wall it in
    for p in pads:
        if not p["net"] or min(p["hw"], p["hh"]) >= 0.2:
            continue
        net = nid[p["net"]]
        for step in range(1, int(LANE / G) + 1):
            if p["hw"] > p["hh"]:
                x = p["cx"] + math.copysign(p["hw"] + step * G, p["cx"] - p["fcx"]); y = p["cy"]
            else:
                x = p["cx"]; y = p["cy"] + math.copysign(p["hh"] + step * G, p["cy"] - p["fcy"])
            ix, iy = int(round(x / G)), int(round(y / G))
            for arr in (m.thin, m.wide):
                if arr[0, ix, iy] == 0:
                    arr[0, ix, iy] = net
    by_net = {}
    for p in pads:
        if p["net"] and not p["npth"]:
            by_net.setdefault(p["net"], []).append(p)

    def span(ps):
        return (max(p["cx"] for p in ps) - min(p["cx"] for p in ps)) + (max(p["cy"] for p in ps) - min(p["cy"] for p in ps))
    fine = lambda n: not any(min(p["hw"], p["hh"]) < 0.2 for p in by_net[n])     # nets on fine-pitch pins go first
    order = sorted((n for n in by_net if len(by_net[n]) > 1),
                   key=lambda n: (n == "GND", n in ("+3V3", "/GND_BUS", "/+5V_BUS"), fine(n), span(by_net[n])))
    if order_hint:
        order = [n for n in order_hint if n in order] + [n for n in order if n not in order_hint]

    tracks, vias, failed = [], [], []
    for name in order:
        net = nid[name]; ps = by_net[name]
        wide = name in WIDE_NETS
        w = W_WIDE if wide else W_THIN
        own = (m.wide if wide else m.thin)
        tree = list(ps[0]["cells"]); done = [ps[0]]; rest = ps[1:]
        while rest:
            nxt = min(rest, key=lambda p: min(abs(p["cx"] - q["cx"]) + abs(p["cy"] - q["cy"]) for q in done))
            rest.remove(nxt)
            target = np.zeros(2 * NX * NY, np.uint8)
            target[np.array(nxt["cells"], np.int64)] = 1
            end, prev = astar(own.ravel(), m.via.ravel(), m.pad.ravel(), net, np.array(tree, np.int64), target,
                              int(round(nxt["cx"] / G)), int(round(nxt["cy"] / G)), NX, NY, 14.0)
            if end < 0:
                failed.append((name, nxt["ref"], nxt["num"]))
                continue
            path = [end]
            while prev[path[-1]] >= 0:
                path.append(int(prev[path[-1]]))
            pts = [(i // (NX * NY), (i % (NX * NY)) // NY, i % NY) for i in path]
            for a, b in zip(pts, pts[1:]):
                if a[0] != b[0]:
                    if not (m.pad[a[0], a[1], a[2]] == net and m.pad[b[0], b[1], b[2]] == net):
                        vias.append((a[1] * G, a[2] * G, name))
                        for lay in (0, 1):
                            m.disc(lay, a[1] * G, a[2] * G, VIA_D / 2, net)
                else:
                    tracks.append((a[0], a[1] * G, a[2] * G, b[1] * G, b[2] * G, w, name))
            for lay, x, y in pts:
                m.disc(lay, x * G, y * G, w / 2, net)
            tree.extend(path); tree.extend(nxt["cells"]); done.append(nxt)
        if verbose:
            print("  %-12s %d pads" % (name, len(ps)), flush=True)
    return tracks, vias, failed


def merge(tracks):
    """Join grid steps that run on in a straight line."""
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


def write(board, tracks, vias, out):
    layer = {0: pcbnew.F_Cu, 1: pcbnew.B_Cu}
    for lay, x1, y1, x2, y2, w, name in merge(tracks):
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(P(x1, y1)); t.SetEnd(P(x2, y2)); t.SetWidth(mm(w)); t.SetLayer(layer[lay])
        t.SetNet(board.FindNet(name)); board.Add(t)
    for x, y, name in vias:
        v = pcbnew.PCB_VIA(board)
        v.SetPosition(P(x, y)); v.SetWidth(pcbnew.F_Cu, mm(VIA_D)); v.SetDrill(mm(VIA_DRILL))
        v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetNet(board.FindNet(name)); board.Add(v)
    # ground fills: module ground left of the barrier, data-cable ground right of it
    def zone(net, x0, x1, lay, y0=0.6, y1=H - 0.6):
        z = pcbnew.ZONE(board); z.SetLayer(lay); z.SetNet(board.FindNet(net))
        z.SetLocalClearance(mm(0.3)); z.SetMinThickness(mm(0.25)); z.SetPadConnection(pcbnew.ZONE_CONNECTION_THT_THERMAL)
        z.SetThermalReliefGap(mm(0.3)); z.SetThermalReliefSpokeWidth(mm(0.4)); z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        o = z.Outline(); o.NewOutline()
        for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
            o.Append(P(x, y).x, P(x, y).y)
        board.Add(z)
    for lay in (pcbnew.F_Cu, pcbnew.B_Cu):
        zone("GND", 0.6, XB - KEEP - 0.25, lay)
        zone("/GND_BUS", XB + KEEP + 0.25, W - 0.6, lay)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    board.SetFileName(out)
    pcbnew.SaveBoard(out, board)


def main():
    import random
    src = os.path.join(HERE, "build", "battery-module-unrouted.kicad_pcb")
    out = os.path.join(HERE, "build", "battery-module.kicad_pcb")
    random.seed(1)
    hint = None; best = None
    for attempt in range(60):
        board, pads = load(src)
        tracks, vias, failed = route(board, pads, hint, verbose=False)
        print("pass %d: %d track steps, %d vias, not made: %s" % (attempt + 1, len(tracks), len(vias), failed), flush=True)
        if best is None or len(failed) < len(best[3]) or (len(failed) == len(best[3]) and len(vias) < len(best[2])):
            best = (board, tracks, vias, failed)
        if not failed:
            break
        # nets that failed go first next time, in a shuffled order
        first = list(dict.fromkeys([f[0] for f in failed] + (hint or [])))
        head = first[:len({f[0] for f in failed})]; tail = first[len(head):]
        random.shuffle(tail)
        hint = head + tail
    board, tracks, vias, failed = best
    write(board, tracks, vias, out)
    # the finished board goes next to the schematic, and the board rules are merged into that project file
    import json, shutil
    kdir = os.path.join(HERE, "..", "kicad")
    shutil.copy(out, os.path.join(kdir, "battery-module.kicad_pcb"))
    made = json.load(open(src.replace(".kicad_pcb", ".kicad_pro")))
    pro_path = os.path.join(kdir, "battery-module.kicad_pro")
    pro = json.load(open(pro_path))
    pro["board"] = made["board"]; pro["net_settings"] = made["net_settings"]
    json.dump(pro, open(pro_path, "w"), indent=2)
    print("wrote", os.path.join(kdir, "battery-module.kicad_pcb"), "unrouted:", len(failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
