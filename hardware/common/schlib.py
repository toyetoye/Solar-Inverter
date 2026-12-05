"""Shared schematic writer for the main-unit boards.

A board's make_schematic.py declares blocks of parts, each pin mapped to a net name. This module lays the
parts out on a sheet, gives every pin a short stub with a net label, writes the KiCad schematic, and saves
the intended netlist so that check_netlist() can compare it with what KiCad reads back from the drawing.

The drawing is a labelled parts sheet, not a hand-drawn circuit diagram: connections are shown by net names.
"""
import json, math, os, re, subprocess, tempfile, uuid

SYMDIR = "/usr/share/kicad/symbols"
FONT = "(font (size 1.27 1.27))"
CHAR = 1.12                      # width of one label character, mm
STUB = 2.54
ROT = {0: lambda x, y: (x, y), 90: lambda x, y: (y, -x), 180: lambda x, y: (-x, -y), 270: lambda x, y: (-y, x)}
UP, DOWN, LEFT, RIGHT = (0, -1), (0, 1), (-1, 0), (1, 0)
LABEL = {RIGHT: (0, "left"), LEFT: (180, "right"), UP: (90, "left"), DOWN: (270, "right")}
PAPER = [("A3", 420, 297), ("A2", 594, 420), ("A1", 841, 594), ("A0", 1189, 841)]


def r2(v):
    return round(v + 0.0, 4)


def grid(v):
    return round(v / 1.27) * 1.27


def _block(text, start):
    depth, i, in_str = 0, start, False
    while i < len(text):
        ch = text[i]
        if in_str:
            if ch == "\\": i += 1
            elif ch == '"': in_str = False
        elif ch == '"': in_str = True
        elif ch == "(": depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0: return text[start:i + 1]
        i += 1
    raise ValueError("unbalanced")


_cache = {}


def _libtext(lib):
    if lib not in _cache:
        path = lib if os.path.isabs(lib) else os.path.join(SYMDIR, lib + ".kicad_sym")
        _cache[lib] = open(path).read()
    return _cache[lib]


def _props(b):
    out, i = [], 0
    while True:
        i = b.find('(property "', i)
        if i < 0:
            return out
        pb = _block(b, i)
        out.append((i, pb))
        i += len(pb)


def load_symbol(lib, name):
    """Return (text for lib_symbols, pins). Derived symbols are flattened. Each pin carries its unit (0 = all)."""
    text = _libtext(lib)
    libname = os.path.splitext(os.path.basename(lib))[0]
    i = text.index(f'\n\t(symbol "{name}"') + 1
    blk = _block(text, text.index("(", i))
    m = re.search(r'\(extends "([^"]+)"\)', blk)
    if m:
        base = m.group(1)
        j = text.index(f'\n\t(symbol "{base}"') + 1
        bblk = _block(text, text.index("(", j))
        own = _props(blk)
        bblk = bblk.replace(f'(symbol "{base}"', f'(symbol "{name}"', 1).replace(f'"{base}_', f'"{name}_')
        base_props = _props(bblk)
        first = base_props[0][0]
        for k, pb in reversed(base_props):
            bblk = bblk[:k] + bblk[k + len(pb):]
        blk = bblk[:first] + "\n\t\t".join(pb for _, pb in own) + bblk[first:]
    out = blk.replace(f'(symbol "{name}"', f'(symbol "{libname}:{name}"', 1)
    pins = []
    for m in re.finditer(r'\(symbol "%s_(\d+)_(\d+)"' % re.escape(name), blk):
        unit, style = int(m.group(1)), int(m.group(2))
        if style > 1:
            continue
        sub = _block(blk, m.start())
        for p in re.split(r'\(pin ', sub)[1:]:
            mt = re.match(r'(\w+) (\w+)\s*\(at ([-\d.]+) ([-\d.]+)(?: (\d+))?\)', p)
            if not mt:
                continue
            nm = re.search(r'\(name "([^"]*)"', p); nb = re.search(r'\(number "([^"]*)"', p)
            if not nb:
                continue
            pins.append({"type": mt.group(1), "x": float(mt.group(3)), "y": float(mt.group(4)),
                         "angle": int(mt.group(5) or 0), "name": nm.group(1), "number": nb.group(1), "unit": unit,
                         "hidden": "(hide yes)" in p.split("(name")[0]})
    return out, pins


def make_symbol(name, left, right, ref="U", footprint="", desc="", top=(), bottom=()):
    """Text of a simple box symbol. left/right/top/bottom are lists of (pin name, number, type) or None for a gap."""
    rows = max(len(left), len(right), 1)
    cols = max(len(top), len(bottom), 1)
    hw = max(7.62, grid(2.54 + max([len(p[0]) for p in list(left) + list(right) if p] + [4]) * 1.0),
             grid(cols * 1.27 + 2.54))
    hh = grid(rows * 1.27 + 1.27)

    def pin(typ, x, y, ang, nm, num):
        return (f'\t\t\t(pin {typ} line (at {x:g} {y:g} {ang}) (length 2.54)\n'
                f'\t\t\t\t(name "{nm}" (effects (font (size 1.27 1.27))))\n'
                f'\t\t\t\t(number "{num}" (effects (font (size 1.27 1.27)))))\n')
    pins = ""
    for side, x, ang in ((left, -hw - 2.54, 0), (right, hw + 2.54, 180)):
        for i, p in enumerate(side):
            if p:
                pins += pin(p[2], x, hh - 1.27 - 2.54 * i, ang, p[0], p[1])
    for side, y, ang in ((top, hh + 2.54, 270), (bottom, -hh - 2.54, 90)):
        for i, p in enumerate(side):
            if p:
                pins += pin(p[2], -(len(side) - 1) * 1.27 + 2.54 * i, y, ang, p[0], p[1])

    def prop(k, v, x, y, hide=False):
        h = " (hide yes)" if hide else ""
        return f'\t\t(property "{k}" "{v}" (at {x:g} {y:g} 0) (effects (font (size 1.27 1.27)){h}))\n'
    return (f'\t(symbol "{name}" (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes)\n'
            + prop("Reference", ref, -hw, hh + 1.27) + prop("Value", name, hw / 2, hh + 1.27)
            + prop("Footprint", footprint, 0, 0, True) + prop("Datasheet", "~", 0, 0, True)
            + prop("Description", desc, 0, 0, True)
            + f'\t\t(symbol "{name}_0_1"\n\t\t\t(rectangle (start {-hw:g} {hh:g}) (end {hw:g} {-hh:g})\n'
              '\t\t\t\t(stroke (width 0.254) (type default)) (fill (type background))))\n'
            + f'\t\t(symbol "{name}_1_1"\n' + pins + '\t\t)\n\t)\n')


def write_symbol_lib(path, symbols):
    with open(path, "w") as f:
        f.write('(kicad_symbol_lib (version 20241209) (generator "make_schematic") (generator_version "9.0")\n'
                + "".join(symbols) + ')\n')


class Sch:
    def __init__(self, project, seed):
        self.project = project
        self.ns = uuid.uuid5(uuid.UUID("6c1f0d7e-2b0a-4f43-9a52-0b8a5d3e9f10"), seed)
        self.root = str(uuid.uuid5(self.ns, "root"))
        self.items, self.libs, self.libpins, self.intent = [], {}, {}, {}
        self.wires = []
        self.n, self.nflg = 0, 0
        self.blocks = []
        self.fields = {}            # ref -> extra fields
        self.power = []

    def uid(self):
        self.n += 1
        return str(uuid.uuid5(self.ns, f"item{self.n}"))

    def lib(self, lib, name):
        key = f"{os.path.splitext(os.path.basename(lib))[0]}:{name}"
        if key not in self.libs:
            text, pins = load_symbol(lib, name)
            self.libs[key] = text
            self.libpins[key] = pins
        return key

    # ---- declaring ---------------------------------------------------------------------------------
    def block(self, title, note=""):
        self.blocks.append(dict(title=title, note=note, parts=[]))

    def part(self, lib, name, ref, value, nets, fp, **fields):
        """nets: pin number -> net name, or None for a pin left open on purpose.
        fields: LCSC, MPN, Note, and dnp=True for a part that is not fitted."""
        key = self.lib(lib, name)
        pins = self.libpins[key]
        if any(p["ref"] == ref for b in self.blocks for p in b["parts"]):
            raise KeyError(f"{ref} is used twice")
        nums = {p["number"] for p in pins}
        for n in nums:
            if n not in nets:
                raise KeyError(f"{ref}: no net given for pin {n}")
        for n in nets:
            if n not in nums:
                raise KeyError(f"{ref}: symbol {name} has no pin {n}")
        for n, net in nets.items():
            if net is not None:
                self.intent.setdefault(net, []).append([ref, n])
        self.blocks[-1]["parts"].append(dict(key=key, ref=ref, value=value, nets=dict(nets), fp=fp, fields=fields))

    def R(self, ref, value, a, b, fp, **f):
        self.part("Device", "R", ref, value, {"1": a, "2": b}, fp, **f)

    def C(self, ref, value, a, b, fp, **f):
        self.part("Device", "C", ref, value, {"1": a, "2": b}, fp, **f)

    def CP(self, ref, value, plus, minus, fp, **f):
        self.part("Device", "C_Polarized", ref, value, {"1": plus, "2": minus}, fp, **f)

    def D(self, ref, value, k, a, fp, sym="D", **f):
        self.part("Device", sym, ref, value, {"1": k, "2": a}, fp, **f)

    # ---- emitting ----------------------------------------------------------------------------------
    def _wire(self, a, b):
        a, b = (r2(a[0]), r2(a[1])), (r2(b[0]), r2(b[1]))
        if a != b:
            self.wires.append((a, b))

    def _label(self, net, p, d):
        ang, just = LABEL[d]
        self.items.append(f'\t(label "{net}" (at {r2(p[0])} {r2(p[1])} {ang}) (effects {FONT} (justify {just} bottom)) '
                          f'(uuid "{self.uid()}"))')

    def _text(self, s, x, y, size=1.8, bold=False):
        s = s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
        b = " (bold yes)" if bold else ""
        self.items.append(f'\t(text "{s}" (exclude_from_sim no) (at {r2(x)} {r2(y)} 0) '
                          f'(effects (font (size {size} {size}){b}) (justify left top)) (uuid "{self.uid()}"))')

    @staticmethod
    def _geom(pin, rot):
        dx, dy = ROT[rot](pin["x"], -pin["y"])
        a = math.radians(pin["angle"])
        ox, oy = ROT[rot](-round(math.cos(a)), round(math.sin(a)))
        return (dx, dy), (ox, oy)

    def _extent(self, pins, nets, rot):
        """Bounding box, relative to the symbol origin, of pins, stubs and labels."""
        x0 = y0 = 1e9; x1 = y1 = -1e9
        for p in pins:
            (px, py), (ox, oy) = self._geom(p, rot)
            net = nets.get(p["number"])
            ln = STUB + (len(net) * CHAR + 1.0 if net else 1.0)
            ex, ey = px + ox * ln, py + oy * ln
            pad = 1.4
            x0 = min(x0, px, ex, px - pad if oy else px); x1 = max(x1, px, ex, px + pad if oy else px)
            y0 = min(y0, py, ey, py - pad if ox else py); y1 = max(y1, py, ey, py + pad if ox else py)
        return x0, y0, x1, y1

    def _emit(self, part, unit, x, y, rot, units):
        key = part["key"]
        pins = [p for p in self.libpins[key] if p["unit"] in (0, unit)] if units > 1 else self.libpins[key]
        ref, value = part["ref"], part["value"]
        two = len(self.libpins[key]) == 2 and key.startswith("Device:")
        ang = 90 if rot == 90 else 0
        if two:
            rp, vp = (x, y - 2.6), (x, y + 2.9)
        else:
            e = self._extent(pins, {}, rot)
            rp, vp = (x + e[0] + 1.0, y + e[1] - 5.6), (x + e[0] + 1.0, y + e[1] - 3.6)
        just = "" if two else " (justify left)"
        f = [f'\t\t(property "Reference" "{ref}" (at {r2(rp[0])} {r2(rp[1])} {ang}) (effects {FONT}{just}))',
             f'\t\t(property "Value" "{value}" (at {r2(vp[0])} {r2(vp[1])} {ang}) (effects {FONT}{just}))',
             f'\t\t(property "Footprint" "{part["fp"]}" (at {r2(x)} {r2(y)} 0) (effects {FONT} (hide yes)))',
             f'\t\t(property "Datasheet" "~" (at {r2(x)} {r2(y)} 0) (effects {FONT} (hide yes)))']
        dnp = "yes" if part["fields"].get("dnp") else "no"
        for k, v in part["fields"].items():
            if k != "dnp" and v:
                f.append(f'\t\t(property "{k}" "{v}" (at {r2(x)} {r2(y)} 0) (effects {FONT} (hide yes)))')
        pl = "\n".join(f'\t\t(pin "{p["number"]}" (uuid "{self.uid()}"))' for p in pins)
        self.items.append(
            f'\t(symbol (lib_id "{key}") (at {r2(x)} {r2(y)} {rot}) (unit {unit})\n'
            f'\t\t(exclude_from_sim no) (in_bom yes) (on_board yes) (dnp {dnp})\n'
            f'\t\t(uuid "{self.uid()}")\n' + "\n".join(f) + "\n" + pl + "\n"
            f'\t\t(instances (project "{self.project}" (path "/{self.root}" (reference "{ref}") (unit {unit}))))\n\t)')
        for p in pins:
            (dx, dy), d = self._geom(p, rot)
            pp = (x + dx, y + dy)
            net = part["nets"].get(p["number"])
            if net is None:
                if p["type"] != "no_connect":
                    self.items.append(f'\t(no_connect (at {r2(pp[0])} {r2(pp[1])}) (uuid "{self.uid()}"))')
                continue
            q = (pp[0] + d[0] * STUB, pp[1] + d[1] * STUB)
            self._wire(pp, q)
            self._label(net, q, d)

    def _flag(self, net, x, y):
        key = self.lib("power", "PWR_FLAG")
        self.nflg += 1
        ref = f"#FLG{self.nflg:02d}"
        self.items.append(
            f'\t(symbol (lib_id "{key}") (at {r2(x)} {r2(y)} 0) (unit 1)\n'
            f'\t\t(exclude_from_sim no) (in_bom no) (on_board yes) (dnp no)\n\t\t(uuid "{self.uid()}")\n'
            f'\t\t(property "Reference" "{ref}" (at {r2(x)} {r2(y)} 0) (effects {FONT} (hide yes)))\n'
            f'\t\t(property "Value" "PWR_FLAG" (at {r2(x)} {r2(y - 5)} 0) (effects {FONT}))\n'
            f'\t\t(property "Footprint" "" (at {r2(x)} {r2(y)} 0) (effects {FONT} (hide yes)))\n'
            f'\t\t(property "Datasheet" "~" (at {r2(x)} {r2(y)} 0) (effects {FONT} (hide yes)))\n'
            f'\t\t(pin "1" (uuid "{self.uid()}"))\n'
            f'\t\t(instances (project "{self.project}" (path "/{self.root}" (reference "{ref}") (unit 1))))\n\t)')
        self._wire((x, y), (x, y + 2.54))
        self._label(net, (x, y + 2.54), DOWN)

    def _layout(self, colw):
        """Lay every block out in a column of width colw. Returns a list of (block, height, placements)."""
        out = []
        for b in self.blocks:
            lines = b["note"].count("\n") + 1 if b["note"] else 0
            y = 7.0 + lines * 2.9 + 3.0
            place = []
            big, small = [], []
            for part in b["parts"]:
                pins = self.libpins[part["key"]]
                (small if len(pins) == 2 and part["key"].startswith("Device:") else big).append(part)
            # multi-pin parts, unit by unit, in rows
            x, rowh = 0.0, 0.0
            for part in big:
                pins = self.libpins[part["key"]]
                units = sorted({p["unit"] for p in pins if p["unit"] > 0}) or [1]
                for u in units:
                    ps = [p for p in pins if p["unit"] in (0, u)] if len(units) > 1 else pins
                    e = self._extent(ps, part["nets"], 0)
                    w = grid(e[2] - e[0] + 6.0) + 2.54; h = grid(e[3] - e[1] + 12.0) + 2.54
                    if x + w > colw and x > 0:
                        x = 0.0; y += rowh; rowh = 0.0
                    place.append((part, u, len(units), x - e[0] + 3.0, y - e[1] + 8.0, 0))
                    x += w; rowh = max(rowh, h)
            y += rowh
            # two-pin parts on a regular grid
            if small:
                lab = max(len(n or "") for p in small for n in p["nets"].values())
                le = re_ = 3.81 + STUB + lab * CHAR + 1.5
                cw = grid(le + re_ + 3.0) + 1.27
                ncol = max(1, int(colw // cw))
                for i, part in enumerate(small):
                    cx = (i % ncol) * cw + le + 1.0
                    cy = y + 6.0 + (i // ncol) * 10.16
                    lp = self.libpins[part["key"]]
                    rot = 90 if abs(lp[0]["x"] - lp[1]["x"]) < 0.01 else (0 if lp[0]["x"] < lp[1]["x"] else 180)
                    place.append((part, 1, 1, cx, cy, rot))
                y += 6.0 + ((len(small) - 1) // ncol + 1) * 10.16
            out.append((b, y + 4.0, place))
        return out

    def write(self, path, title, rev, comments=()):
        margin, gap = 15.0, 8.0
        for paper, pw, ph in PAPER:
            ncols = max(1, int((pw - 2 * margin + gap) // 200))
            colw = (pw - 2 * margin - gap * (ncols - 1)) / ncols
            laid = self._layout(colw - 4.0)
            col, y, pos, ok = 0, margin, [], True
            for b, h, place in laid:
                if y + h > ph - margin - 30 and y > margin:
                    col += 1; y = margin
                if col >= ncols or h > ph - 2 * margin - 30:
                    ok = False; break
                pos.append((b, margin + col * (colw + gap), y, h, place))
                y += h + 5.0
            if ok:
                break
        else:
            raise RuntimeError("the schematic does not fit on A0")
        for b, bx, by, h, place in pos:
            bx, by = grid(bx), grid(by)
            self.items.append(f'\t(rectangle (start {r2(bx)} {r2(by)}) (end {r2(bx + colw)} {r2(by + h)}) '
                              f'(stroke (width 0.15) (type dash)) (fill (type none)) (uuid "{self.uid()}"))')
            self._text(b["title"], bx + 2.0, by + 1.8, 2.3, True)
            if b["note"]:
                self._text(b["note"], bx + 2.0, by + 6.4, 1.6)
            for part, unit, units, x, y, rot in place:
                self._emit(part, unit, grid(bx + 2.0 + x), grid(by + y), rot, units)
        # power flags, bottom left
        for i, net in enumerate(self.power):
            self._flag(net, grid(margin + 12 + i * 22.86), grid(ph - margin - 18))
        self._text("Power flags (tell the rules check which nets are supplies)", margin, ph - margin - 30, 1.6)
        for a, b in self.wires:
            self.items.append(f'\t(wire (pts (xy {a[0]} {a[1]}) (xy {b[0]} {b[1]})) '
                              f'(stroke (width 0) (type default)) (uuid "{self.uid()}"))')
        libs = "\n".join("\t\t" + t.replace("\n", "\n\t") for t in self.libs.values())
        cm = "".join(f'\n\t\t(comment {i + 1} "{c}")' for i, c in enumerate(comments))
        with open(path, "w") as f:
            f.write(f'(kicad_sch (version 20250114) (generator "make_schematic") (generator_version "9.0")\n'
                    f'\t(uuid "{self.root}")\n\t(paper "{paper}")\n'
                    f'\t(title_block (title "{title}") (date "2026-12-04") (rev "{rev}"){cm})\n'
                    f'\t(lib_symbols\n{libs}\n\t)\n' + "\n".join(self.items) + "\n"
                    f'\t(sheet_instances (path "/" (page "1")))\n\t(embedded_fonts no)\n)\n')
        with open(os.path.join(os.path.dirname(path), "intended-netlist.json"), "w") as f:
            json.dump({k: sorted(v) for k, v in sorted(self.intent.items())}, f, indent=1)
        nparts = len({r for v in self.intent.values() for r, _ in v})
        print(f"{self.project}: {nparts} parts, {len(self.intent)} nets, paper {paper}")


def check(sch_path):
    """Run KiCad's electrical rules check and compare KiCad's netlist with the intended one. Returns True if clean."""
    here = os.path.dirname(os.path.abspath(sch_path))
    tmp = tempfile.mkdtemp()
    out = os.path.join(tmp, "netlist.net")
    subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadsexpr", "-o", out, sch_path],
                   check=True, capture_output=True)
    text = open(out).read()
    drawn = {}
    for blk in re.split(r'\(net \(code', text)[1:]:
        name = re.search(r'\(name "([^"]*)"', blk).group(1)
        nodes = frozenset(n for n in re.findall(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"\)', blk)
                          if not n[0].startswith("#"))
        if nodes:
            drawn[nodes] = name
    intended = {frozenset(map(tuple, v)): k for k, v in json.load(open(os.path.join(here, "intended-netlist.json"))).items()}
    ok = True
    for nodes, name in intended.items():
        if nodes not in drawn:
            ok = False
            print(f"MISMATCH net {name}: intended {sorted(nodes)}")
            for dn, dname in drawn.items():
                if dn & nodes:
                    print(f"    drawing has {dname}: {sorted(dn)}")
    for nodes, name in drawn.items():
        if nodes not in intended and len(nodes) > 1 and not any(nodes & i for i in intended):
            ok = False
            print(f"EXTRA net in drawing {name}: {sorted(nodes)}")
    print(f"netlist: {len(intended)} intended nets, {len(drawn)} in the drawing:", "all match" if ok else "DIFFERENCES")
    rep = os.path.join(tmp, "erc.json")
    subprocess.run(["kicad-cli", "sch", "erc", "--format", "json", "--severity-all", "-o", rep, sch_path],
                   capture_output=True)
    d = json.load(open(rep))
    viol = [v for s in d.get("sheets", []) for v in s.get("violations", [])]
    err = [v for v in viol if v["severity"] == "error"]; warn = [v for v in viol if v["severity"] == "warning"]
    print(f"rules check: {len(err)} errors, {len(warn)} warnings")
    seen = {}
    for v in viol:
        key = (v["severity"], v["type"], v["description"])
        seen.setdefault(key, []).append("; ".join(i["description"] for i in v.get("items", []))[:150])
    for (sev, typ, desc), items in seen.items():
        print(f"  {sev} {typ} x{len(items)}: {desc}")
        for it in items[:4]:
            print("      ", it)
    return ok and not err
