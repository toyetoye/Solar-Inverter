#!/usr/bin/env python3
"""Generate the schematic of the 8-cell battery module board (revision 0.2, after the design reviews).

Writes battery-module.kicad_sch, battery-module.kicad_sym (the monitor chip symbol),
and intended-netlist.json (which pin is meant to be on which net, used by check_netlist.py).

Run:  python3 make_schematic.py
"""
import json, os, uuid
from kicadlib import load_symbol

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = "battery-module"
NS = uuid.UUID("6c1f0d7e-2b0a-4f43-9a52-0b8a5d3e9f10")
ROOT = str(uuid.uuid5(NS, "root"))

# ----------------------------------------------------------------------------------------
# Monitor chip symbol (TI BQ76952, 48-pin TQFP). Pin numbers from the TI datasheet SLUSE13B.
# ----------------------------------------------------------------------------------------
BQ_LEFT = [("VC16", 48), ("VC15", 1), ("VC14", 2), ("VC13", 3), ("VC12", 4), ("VC11", 5), ("VC10", 6),
           ("VC9", 7), ("VC8", 8), ("VC7", 9), ("VC6", 10), ("VC5", 11), ("VC4", 12), ("VC3", 13),
           ("VC2", 14), ("VC1", 15), ("VC0", 16)]
BQ_RIGHT = [("BAT", 47, "power_in"), ("CP1", 46, "passive"), ("PACK", 42, "passive"), ("LD", 41, "passive"), None,
            ("REGIN", 36, "passive"), ("BREG", 37, "output"), ("REG1", 35, "power_out"), ("REG2", 34, "passive"),
            ("REG18", 24, "power_out"), None,
            ("SCL", 26, "input"), ("SDA", 27, "bidirectional"), ("ALERT", 25, "output"), ("RST_SHUT", 33, "input"), None,
            ("DCHG", 31, "output"), ("DDSG", 32, "output"), ("CFETOFF", 29, "passive"), ("DFETOFF", 30, "passive"), None,
            ("TS1", 21, "passive"), ("TS2", 22, "passive"), ("TS3", 23, "passive"), ("HDQ", 28, "passive"), None,
            ("CHG", 45, "passive"), ("DSG", 43, "passive"), ("PCHG", 40, "passive"), ("PDSG", 39, "passive"),
            ("FUSE", 38, "passive")]


def bq_symbol():
    def pin(typ, x, y, ang, name, num):
        return (f'\t\t\t(pin {typ} line (at {x:g} {y:g} {ang}) (length 2.54)\n'
                f'\t\t\t\t(name "{name}" (effects (font (size 1.27 1.27))))\n'
                f'\t\t\t\t(number "{num}" (effects (font (size 1.27 1.27)))))\n')
    pins = ""
    for i, (name, num) in enumerate(BQ_LEFT):
        pins += pin("passive", -17.78, 20.32 - 2.54 * i, 0, name, num)
    pins += pin("passive", -17.78, -27.94, 0, "SRP", 18)
    pins += pin("passive", -17.78, -30.48, 0, "SRN", 20)
    pins += pin("no_connect", -17.78, -35.56, 0, "NC", 19)
    pins += pin("no_connect", -17.78, -38.1, 0, "NC", 44)
    for i, p in enumerate(BQ_RIGHT):
        if p:
            pins += pin(p[2], 17.78, 38.1 - 2.54 * i, 180, p[0], p[1])
    pins += pin("power_in", 0, -43.18, 90, "VSS", 17)

    def prop(k, v, x, y, hide=False):
        h = " (hide yes)" if hide else ""
        return f'\t\t(property "{k}" "{v}" (at {x:g} {y:g} 0) (effects (font (size 1.27 1.27)){h}))\n'
    return ('\t(symbol "BQ76952" (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes)\n'
            + prop("Reference", "U", -15.24, 41.91) + prop("Value", "BQ76952", 7.62, 41.91)
            + prop("Footprint", "Package_QFP:TQFP-48_7x7mm_P0.5mm", 0, 0, True)
            + prop("Datasheet", "https://www.ti.com/lit/ds/symlink/bq76952.pdf", 0, 0, True)
            + prop("Description", "3 to 16 cell battery monitor and protector, TQFP-48", 0, 0, True)
            + '\t\t(symbol "BQ76952_0_1"\n\t\t\t(rectangle (start -15.24 40.64) (end 15.24 -40.64)\n'
              '\t\t\t\t(stroke (width 0.254) (type default)) (fill (type background))))\n'
            + '\t\t(symbol "BQ76952_1_1"\n' + pins + '\t\t)\n\t)\n')


def iso_symbol():
    """Isolated CAN transceiver TI ISO1042, 8-pin wide body (DWV). Pin numbers from TI datasheet SLLSF09."""
    left = [("VCC1", 1, "power_in"), ("TXD", 2, "input"), ("RXD", 3, "output"), ("GND1", 4, "power_in")]
    right = [("VCC2", 8, "power_in"), ("CANH", 7, "bidirectional"), ("CANL", 6, "bidirectional"), ("GND2", 5, "power_in")]
    pins = ""
    for side, x, ang in ((left, -12.7, 0), (right, 12.7, 180)):
        for i, (name, num, typ) in enumerate(side):
            pins += (f'\t\t\t(pin {typ} line (at {x:g} {3.81 - 2.54 * i:g} {ang}) (length 2.54)\n'
                     f'\t\t\t\t(name "{name}" (effects (font (size 1.27 1.27))))\n'
                     f'\t\t\t\t(number "{num}" (effects (font (size 1.27 1.27)))))\n')

    def prop(k, v, x, y, hide=False):
        h = " (hide yes)" if hide else ""
        return f'\t\t(property "{k}" "{v}" (at {x:g} {y:g} 0) (effects (font (size 1.27 1.27)){h}))\n'
    return ('\t(symbol "ISO1042" (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes)\n'
            + prop("Reference", "U", -7.62, 8.89) + prop("Value", "ISO1042", 5.08, 8.89)
            + prop("Footprint", "Package_SO:SOIC-8_7.5x5.85mm_P1.27mm", 0, 0, True)
            + prop("Datasheet", "https://www.ti.com/lit/ds/symlink/iso1042.pdf", 0, 0, True)
            + prop("Description", "Isolated CAN transceiver, reinforced insulation, 8-pin wide body", 0, 0, True)
            + '\t\t(symbol "ISO1042_0_1"\n\t\t\t(rectangle (start -10.16 7.62) (end 10.16 -7.62)\n'
              '\t\t\t\t(stroke (width 0.254) (type default)) (fill (type background)))\n'
              '\t\t\t(polyline (pts (xy 0 7.62) (xy 0 -7.62)) (stroke (width 0) (type dash)) (fill (type none))))\n'
            + '\t\t(symbol "ISO1042_1_1"\n' + pins + '\t\t)\n\t)\n')


LIBFILE = os.path.join(HERE, PROJECT + ".kicad_sym")
with open(LIBFILE, "w") as f:
    f.write('(kicad_symbol_lib (version 20241209) (generator "make_schematic") (generator_version "9.0")\n'
            + bq_symbol() + iso_symbol() + ')\n')

# ----------------------------------------------------------------------------------------
# Schematic writer
# ----------------------------------------------------------------------------------------
ROT = {0: lambda x, y: (x, y), 90: lambda x, y: (y, -x), 180: lambda x, y: (-x, -y), 270: lambda x, y: (-y, x)}
UP, DOWN, LEFT, RIGHT = (0, -1), (0, 1), (-1, 0), (1, 0)
LABEL = {RIGHT: (0, "left"), LEFT: (180, "right"), UP: (90, "left"), DOWN: (270, "right")}
POWER = {"GND": ("power", "GND", DOWN), "+3V3": ("power", "+3V3", UP)}
FONT = "(font (size 1.27 1.27))"


def r2(v):
    return round(v + 0.0, 4)


class Part:
    def __init__(self, ref, x, y, rot, pins):
        self.ref, self.x, self.y, self.rot, self.pins = ref, x, y, rot, pins

    def p(self, num):
        pin = self.pins[str(num)]
        dx, dy = ROT[self.rot](pin["x"], -pin["y"])
        return (r2(self.x + dx), r2(self.y + dy))

    def out(self, num):
        import math
        pin = self.pins[str(num)]
        a = math.radians(pin["angle"])
        dx, dy = ROT[self.rot](-round(math.cos(a)), round(math.sin(a)))
        return (dx, dy)


class Sch:
    def __init__(self):
        self.items, self.libs, self.libpins, self.intent = [], {}, {}, {}
        self.wires, self.juncs = [], []
        self.n, self.npwr, self.nflg = 0, 0, 0

    def uid(self):
        self.n += 1
        return str(uuid.uuid5(NS, f"item{self.n}"))

    def lib(self, lib, name):
        key = f"{os.path.splitext(os.path.basename(lib))[0]}:{name}"
        if key not in self.libs:
            text, pins = load_symbol(lib, name)
            self.libs[key] = text
            self.libpins[key] = {p["number"]: p for p in pins}
        return key

    # -- primitives ---------------------------------------------------------------------
    def wire(self, *pts):
        for a, b in zip(pts, pts[1:]):
            a, b = (r2(a[0]), r2(a[1])), (r2(b[0]), r2(b[1]))
            if a != b:
                self.wires.append((a, b))

    def junction(self, *pts):
        for p in pts:
            p = (r2(p[0]), r2(p[1]))
            if p not in self.juncs:
                self.juncs.append(p)

    def nc(self, p):
        self.items.append(f'\t(no_connect (at {r2(p[0])} {r2(p[1])}) (uuid "{self.uid()}"))')

    def label(self, net, p, d=RIGHT):
        ang, just = LABEL[d]
        self.items.append(f'\t(label "{net}" (at {r2(p[0])} {r2(p[1])} {ang}) (effects {FONT} (justify {just} bottom)) '
                          f'(uuid "{self.uid()}"))')

    def text(self, s, x, y, size=1.8, bold=False):
        s = s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
        b = " (bold yes)" if bold else ""
        self.items.append(f'\t(text "{s}" (exclude_from_sim no) (at {r2(x)} {r2(y)} 0) '
                          f'(effects (font (size {size} {size}){b}) (justify left top)) (uuid "{self.uid()}"))')

    # -- symbols ------------------------------------------------------------------------
    def _symbol(self, key, ref, value, x, y, rot, fields, fp="", ds="~", in_bom=True):
        pins = self.libpins[key]
        f = []
        for name, val, fx, fy, hide in fields:
            ang = 90 if rot in (90, 270) else 0
            h = " (hide yes)" if hide else ""
            f.append(f'\t\t(property "{name}" "{val}" (at {r2(fx)} {r2(fy)} {ang}) (effects {FONT}{h}))')
        f.append(f'\t\t(property "Footprint" "{fp}" (at {r2(x)} {r2(y)} 0) (effects {FONT} (hide yes)))')
        f.append(f'\t\t(property "Datasheet" "{ds}" (at {r2(x)} {r2(y)} 0) (effects {FONT} (hide yes)))')
        pl = "\n".join(f'\t\t(pin "{n}" (uuid "{self.uid()}"))' for n in pins)
        bom = "yes" if in_bom else "no"
        self.items.append(
            f'\t(symbol (lib_id "{key}") (at {r2(x)} {r2(y)} {rot}) (unit 1)\n'
            f'\t\t(exclude_from_sim no) (in_bom {bom}) (on_board yes) (dnp no)\n'
            f'\t\t(uuid "{self.uid()}")\n' + "\n".join(f) + "\n" + pl + "\n"
            f'\t\t(instances (project "{PROJECT}" (path "/{ROOT}" (reference "{ref}") (unit 1))))\n\t)')
        return Part(ref, x, y, rot, pins)

    def sym(self, lib, name, ref, value, x, y, rot=0, nets=None, manual=(), fp="", ds="~", shape="auto",
            stub=2.54, refpos=None):
        """Place a part. nets maps pin number to net name (None means deliberately unconnected).
        Pins listed in manual are wired by the caller; the rest get a short stub and a net label."""
        key = self.lib(lib, name)
        pins = self.libpins[key]
        part = Part(ref, x, y, rot, pins)
        nets = nets or {}
        # where the reference and value text go
        ends = [part.p(n) for n in pins]
        if shape == "auto":
            if len(pins) == 2 and all(abs(e[0] - x) < 0.01 for e in ends):
                shape = "v2"
            elif len(pins) == 2:
                shape = "h2"
            else:
                shape = "lib"
        w = lambda s: 0.55 * len(s) + 0.3
        if refpos:
            rp, vp = refpos
        elif shape == "v2":
            rp, vp = (x + 2.6 + w(ref), y - 1.3), (x + 2.6 + w(value), y + 1.3)
        elif shape == "h2":
            rp, vp = (x, y - 3.0), (x, y + 3.2)
        elif shape == "fet_r":      # text to the right of a transistor
            rp, vp = (x + 5.5 + w(ref), y - 1.3), (x + 5.5 + w(value), y + 1.3)
        elif shape == "fet_l":      # text to the left of a transistor
            rp, vp = (x - 4.2 - w(ref), y - 1.3), (x - 4.2 - w(value), y + 1.3)
        else:
            import re
            t = self.libs[key]
            def libpos(prop):
                m = re.search(r'\(property "%s" "[^"]*"\s*\(at ([-\d.]+) ([-\d.]+)' % prop, t)
                return (x + float(m.group(1)), y - float(m.group(2)))
            rp, vp = libpos("Reference"), libpos("Value")
        self._symbol(key, ref, value, x, y, rot,
                     [("Reference", ref, rp[0], rp[1], False), ("Value", value, vp[0], vp[1], False)], fp, ds)
        for n in pins:
            if n not in nets:
                raise KeyError(f"{ref}: no net given for pin {n} ({pins[n]['name']})")
            net = nets[n]
            if net is None:
                if pins[n]["type"] != "no_connect":
                    self.nc(part.p(n))
                continue
            self.intent.setdefault(net, []).append([ref, n])
            if n in manual or str(n) in manual:
                continue
            p, d = part.p(n), part.out(n)
            q = (p[0] + d[0] * stub, p[1] + d[1] * stub)
            self.wire(p, q)
            self.attach(net, q, d)
        return part

    def attach(self, net, q, d):
        """Put a net label, or a ground / 3.3 V symbol, at point q with the wire arriving in direction d."""
        if net in POWER:
            lib, name, natural = POWER[net]
            if net == "+3V3" and d != UP:           # keep the 3.3 V arrow upright
                q2 = (q[0], q[1] - 2.54)
                self.wire(q, q2)
                q, d = q2, UP
            if net == "GND" and d in (LEFT, RIGHT, UP):   # keep the ground symbol upright
                q2 = (q[0], q[1] + 2.54) if d != UP else (q[0] + 2.54, q[1])
                self.wire(q, q2)
                if d == UP:
                    q3 = (q2[0], q2[1] + 2.54)
                    self.wire(q2, q3)
                    q2 = q3
                q, d = q2, DOWN
            key = self.lib(lib, name)
            self.npwr += 1
            vy = q[1] - 3.6 if net == "+3V3" else q[1] + 3.8
            self._symbol(key, f"#PWR{self.npwr:03d}", net, q[0], q[1], 0,
                         [("Reference", f"#PWR{self.npwr:03d}", q[0], q[1], True),
                          ("Value", net, q[0], vy, net == "GND")], in_bom=False)
        else:
            self.label(net, q, d)

    def flag(self, net, x, y):
        key = self.lib("power", "PWR_FLAG")
        self.nflg += 1
        self._symbol(key, f"#FLG{self.nflg:02d}", "PWR_FLAG", x, y, 0,
                     [("Reference", f"#FLG{self.nflg:02d}", x, y, True), ("Value", "PWR_FLAG", x, y - 5, False)],
                     in_bom=False)
        self.wire((x, y), (x, y + 2.54))
        self.attach(net, (x, y + 2.54), DOWN)

    def vpart(self, lib, name, ref, value, x, y, top, bottom, fp="", **kw):
        """Vertical two-pin part with a labelled stub at each end (pin 1 at the top)."""
        return self.sym(lib, name, ref, value, x, y, 0, {"1": top, "2": bottom}, fp=fp, **kw)

    def _wires_and_junctions(self):
        """KiCad joins wires only at their ends, so every wire is cut where a junction sits on it."""
        out = []
        for a, b in self.wires:
            inside = []
            for j in self.juncs:
                if j in (a, b):
                    continue
                cross = (b[0] - a[0]) * (j[1] - a[1]) - (b[1] - a[1]) * (j[0] - a[0])
                within = min(a[0], b[0]) <= j[0] <= max(a[0], b[0]) and min(a[1], b[1]) <= j[1] <= max(a[1], b[1])
                if abs(cross) < 1e-6 and within:
                    inside.append(j)
            pts = [a] + sorted(inside, key=lambda j: abs(j[0] - a[0]) + abs(j[1] - a[1])) + [b]
            for p, q in zip(pts, pts[1:]):
                out.append(f'\t(wire (pts (xy {p[0]} {p[1]}) (xy {q[0]} {q[1]})) '
                           f'(stroke (width 0) (type default)) (uuid "{self.uid()}"))')
        for j in self.juncs:
            out.append(f'\t(junction (at {j[0]} {j[1]}) (diameter 0) (color 0 0 0 0) (uuid "{self.uid()}"))')
        return out

    def write(self, path, title, rev):
        self.items += self._wires_and_junctions()
        libs = "\n".join("\t\t" + t.replace("\n", "\n\t") for t in self.libs.values())
        with open(path, "w") as f:
            f.write(f'(kicad_sch (version 20250114) (generator "make_schematic") (generator_version "9.0")\n'
                    f'\t(uuid "{ROOT}")\n\t(paper "A2")\n'
                    f'\t(title_block (title "{title}") (date "2026-12-04") (rev "{rev}")\n'
                    f'\t\t(comment 1 "Second pass after four design reviews, generated by make_schematic.py. Not yet built.")\n'
                    f'\t\t(comment 2 "8 x EVE LF280K cells in series, about 26 V. One of four modules in a 96 V pack."))\n'
                    f'\t(lib_symbols\n{libs}\n\t)\n' + "\n".join(self.items) + "\n"
                    f'\t(sheet_instances (path "/" (page "1")))\n\t(embedded_fonts no)\n)\n')


# Footprints
R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
R2512 = "Resistor_SMD:R_2512_6332Metric"
SOD323 = "Diode_SMD:D_SOD-323"
LED0805 = "LED_SMD:LED_0805_2012Metric"
SOT23 = "Package_TO_SOT_SMD:SOT-23"
SOT235 = "Package_TO_SOT_SMD:SOT-23-5"
MICROFIT8 = "Connector_Molex:Molex_Micro-Fit_3.0_43045-0812_2x04_P3.00mm_Vertical"
MICROFIT10 = "Connector_Molex:Molex_Micro-Fit_3.0_43045-1012_2x05_P3.00mm_Vertical"
SJ = "Jumper:SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm"
SSR = "Package_DIP:SMDIP-4_W9.53mm_Clearance8mm"

s = Sch()

# ----------------------------------------------------------------------------------------
# 1. Cell connections: harness plug, balancing, input filters
# ----------------------------------------------------------------------------------------
PITCH, Y0 = 38.1, 368.3
XJ, XROW, XQ, XDB, XRB, XRIN, XG, XC, XEND = 30.48, 53.34, 96.52, 104.14, 111.76, 124.46, 134.62, 144.78, 165.1


def vcname(n):
    return "VC16" if n == 8 else f"VC{n}"


def cellnet(n):
    """Net of the lead from the stud above cell n. The negative end of cell 1 is board ground."""
    return "GND" if n == 0 else f"B{n}"


s.text("1. CELL CONNECTIONS\nTen leads come from the studs through one keyed plug, J10. Each lead has its own fuse at the stud end.\n"
       "The plug is fitted only after the leads have been checked with the test plug.\n"
       "Per cell: a balancing switch with 8 ohm load (about 0.4 A) and a filter in front of the monitor chip.",
       25, 13, 1.8)
jn = {"1": "GND", "10": "VTOP"}
jn.update({str(n + 1): f"B{n}" for n in range(1, 9)})
s.sym("Connector_Generic", "Conn_01x10", "J10", "CELL HARNESS", XJ, 43.18, 180, jn, fp=MICROFIT10,
      refpos=((XJ - 2, 28.2), (XJ - 2, 58.6)))
s.text("Pin 1: negative of cell 1 (board ground).\nPins 2 to 9: positive of cells 1 to 8.\n"
       "Pin 10: supply, from the positive of cell 8\nthrough its own lead and fuse.", 62, 31, 1.5)

for n in range(9):
    y = Y0 - n * PITCH
    k = 100 + 10 * n
    RIN = s.sym("Device", "R", f"R{k}", "100", XRIN, y, 90, {"1": cellnet(n), "2": vcname(n)},
                manual=("1", "2"), fp=R0603)
    s.wire((XROW, y), RIN.p(1))
    if n == 0:
        s.attach("GND", (XROW, y), LEFT)
    else:
        s.label(f"B{n}", (XROW, y), RIGHT)
    s.wire(RIN.p(2), (XEND, y))
    s.label(vcname(n), (XEND, y), RIGHT)
    if n == 0:
        continue
    yb = y + PITCH
    lo = cellnet(n - 1)
    # balancing switch (PNP), its base resistor and protection diode, and the load
    Q = s.sym("Transistor_BJT", "Q_PNP_BEC", f"Q{k}", "PBSS5240T", XQ, y + 12.7, 180,
              {"1": f"BASE{n}", "2": f"B{n}", "3": f"BAL{n}"}, manual=("1", "2", "3"), fp=SOT23, shape="fet_l")
    xs = Q.p(2)[0]
    RA = s.sym("Device", "R", f"R{k + 2}", "16 2W", xs - 5.08, y + 27.94, 0, {"1": f"BAL{n}", "2": lo},
               manual=("1", "2"), fp=R2512, refpos=((xs - 11.5, y + 26.6), (xs - 11.5, y + 29.2)))
    RB = s.sym("Device", "R", f"R{k + 3}", "16 2W", xs + 5.08, y + 27.94, 0, {"1": f"BAL{n}", "2": lo},
               manual=("1", "2"), fp=R2512)
    s.wire((xs, y), Q.p(2))
    yn1, yn2 = y + 20.32, y + 34.29
    s.wire(Q.p(3), (xs, yn1)); s.wire((xs - 5.08, yn1), (xs + 5.08, yn1))
    s.wire((xs - 5.08, yn1), RA.p(1)); s.wire((xs + 5.08, yn1), RB.p(1))
    s.wire(RA.p(2), (xs - 5.08, yn2)); s.wire(RB.p(2), (xs + 5.08, yn2))
    s.wire((xs - 5.08, yn2), (xs + 5.08, yn2)); s.wire((xs, yn2), (xs, yb))
    s.junction((xs, y), (xs, yn1), (xs, yn2), (xs, yb))
    RBASE = s.sym("Device", "R", f"R{k + 1}", "47", XRB, y + 12.7, 90, {"1": f"BASE{n}", "2": vcname(n)},
                  manual=("1", "2"), fp=R0603)
    DB = s.sym("Device", "D", f"D{k + 1}", "1N4148WS", XDB, y + 6.35, 270, {"1": f"B{n}", "2": f"BASE{n}"},
               manual=("1", "2"), fp=SOD323, refpos=((XDB + 4.6, y + 4.2), (XDB + 7.6, y + 6.8)))
    assert DB.p(1)[1] < DB.p(2)[1]
    s.wire(Q.p(1), RBASE.p(1))
    s.wire(RBASE.p(2), (XG, y + 12.7), (XG, y)); s.junction((XG, y))
    s.wire((XDB, y), DB.p(1)); s.wire(DB.p(2), (XDB, y + 12.7))
    s.junction((XDB, y), (XDB, y + 12.7))
    # filter capacitor between neighbouring chip inputs
    C = s.sym("Device", "C", f"C{k}", "220n", XC, y + 19.05, 0, {"1": vcname(n), "2": vcname(n - 1)},
              manual=("1", "2"), fp=C0603)
    s.wire((XC, y), C.p(1)); s.wire(C.p(2), (XC, yb))
    s.junction((XC, y), (XC, yb))

# ----------------------------------------------------------------------------------------
# 2. Monitor chip
# ----------------------------------------------------------------------------------------
UX, UY = 218.44, 200.66
s.text("2. MONITOR CHIP\nMeasures all eight cells, switches balancing,\n"
       "and trips on its own (over and under voltage,\ntemperature) without help from the processor.\n"
       "Eight cells on a 16-cell chip: inputs VC8 to\nVC15 are joined to VC7.", 188, 128, 1.8)
bq_nets = {"48": "VC16", "17": "GND", "18": "GND", "20": "GND", "19": None, "44": None,
           "47": "BAT", "46": "BAT", "42": "PACK", "41": "GND", "36": "REGIN", "37": "BREG", "35": "+3V3",
           "34": None, "24": "REG18", "26": "I2C_SCL", "27": "I2C_SDA", "25": "BQ_ALERT", "33": "BQ_RST",
           "31": "DCHG", "32": "DDSG", "29": None, "30": None, "21": "TS_A", "22": "TS2_WAKE", "23": "TS_B",
           "28": "TS_C", "45": None, "43": None, "40": None, "39": None, "38": None}
for name, num in BQ_LEFT[1:]:
    idx = int(name[2:])
    bq_nets[str(num)] = "VC7" if idx >= 7 else name
tied = [str(num) for name, num in BQ_LEFT[1:] if int(name[2:]) >= 7]       # VC15 .. VC7
U1 = s.sym(LIBFILE, "BQ76952", "U1", "BQ7695202", UX, UY, 0, bq_nets, manual=tied + ["35", "41"],
           fp="Package_QFP:TQFP-48_7x7mm_P0.5mm", ds="https://www.ti.com/lit/ds/symlink/bq76952.pdf")
p35 = U1.p(35)
s.wire(p35, (p35[0] + 22.86, p35[1]))
s.attach("+3V3", (p35[0] + 22.86, p35[1]), RIGHT)
p41 = U1.p(41)
s.wire(p41, (p41[0] + 15.24, p41[1]))
s.attach("GND", (p41[0] + 15.24, p41[1]), RIGHT)
xb = U1.p(tied[0])[0] - 2.54
for num in tied:
    s.wire(U1.p(num), (xb, U1.p(num)[1]))
s.wire((xb, U1.p(tied[0])[1]), (xb, U1.p(tied[-1])[1]))
s.junction(*[(xb, U1.p(num)[1]) for num in tied[1:]])
s.wire((xb, U1.p(tied[-1])[1]), (xb - 2.54, U1.p(tied[-1])[1]))
s.label("VC7", (xb - 2.54, U1.p(tied[-1])[1]), LEFT)

# ----------------------------------------------------------------------------------------
# 3. Supply for the chip and the 3.3 V rail
# ----------------------------------------------------------------------------------------
s.text("3. BOARD SUPPLY\nThe chip is fed from the top of the module through a diode and filter.\n"
       "Q1 drops the module voltage to about 5.5 V; the chip then makes\n3.3 V (its REG1 output) for the processor.",
       275, 28, 1.8)
y = 50.8
D1 = s.sym("Device", "D", "D1", "BAS21HT1G", 289.56, y, 180, {"2": "VTOP", "1": "BAT_D"}, manual=("1",), fp=SOD323)
R1 = s.sym("Device", "R", "R1", "100", 304.8, y, 90, {"1": "BAT_D", "2": "BAT"}, manual=("1", "2"), fp=R0603)
C1 = s.sym("Device", "C", "C1", "1u 50V", 314.96, y + 7.62, 0, {"1": "BAT", "2": "GND"}, manual=("1",), fp=C0805)
s.wire(D1.p(1), R1.p(1)); s.wire(R1.p(2), (327.66, y)); s.label("BAT", (327.66, y), RIGHT)
s.wire((314.96, y), C1.p(1)); s.junction((314.96, y))
y = 81.28
D2 = s.sym("Device", "D", "D2", "BAS21HT1G", 289.56, y, 180, {"2": "VTOP", "1": "REG_D"}, manual=("1",), fp=SOD323)
R3 = s.sym("Device", "R", "R3", "220 1W", 304.8, y, 90, {"1": "REG_D", "2": "REG_C"}, manual=("1", "2"), fp=R2512)
Q1 = s.sym("Transistor_BJT", "BCP56", "Q1", "BCP56", 330.2, y + 5.08, 0,
           {"1": "BREG", "2": "REG_C", "4": "REG_C", "3": "REGIN"}, manual=("1", "2", "3", "4"),
           fp="Package_TO_SOT_SMD:SOT-223-3_TabPin2", shape="fet_r", refpos=((342, y + 3.8), (342, y + 6.4)))
R2 = s.sym("Device", "R", "R2", "10M", 322.58, y + 12.7, 0, {"1": "BREG", "2": "GND"}, manual=("1",), fp=R0603,
           refpos=((317.2, y + 11.4), (317.2, y + 14)))
C2 = s.sym("Device", "C", "C2", "22n", 345.44, y + 22.86, 0, {"1": "REGIN", "2": "GND"}, manual=("1",), fp=C0603)
s.wire(D2.p(1), R3.p(1)); s.wire(R3.p(2), Q1.p(2), Q1.p(4))
s.wire(Q1.p(1), (317.5, y + 5.08)); s.label("BREG", (317.5, y + 5.08), LEFT)
s.wire((322.58, y + 5.08), R2.p(1)); s.junction((322.58, y + 5.08))
ye = y + 15.24
s.wire(Q1.p(3), (Q1.p(3)[0], ye), (353.06, ye)); s.label("REGIN", (353.06, ye), RIGHT)
s.wire((345.44, ye), C2.p(1)); s.junction((345.44, ye))
s.vpart("Device", "R", "R4", "10k", 370.84, 55.88, "VTOP", "PACK", R0603)
s.vpart("Device", "C", "C3", "4u7", 383.54, 55.88, "REG18", "GND", C0805)
s.vpart("Device", "C", "C4", "4u7", 396.24, 55.88, "+3V3", "GND", C0805)
s.flag("BAT", 370.84, 86.36)
s.flag("GND", 383.54, 86.36)

# ----------------------------------------------------------------------------------------
# 4. Temperature sensors
# ----------------------------------------------------------------------------------------
s.text("4. TEMPERATURE SENSORS\n10 k sensors on leads, clipped to cell terminals away from the\n"
       "balancing resistors. Each input has a series resistor and a small capacitor.", 275, 116, 1.8)
for i, (ref, net) in enumerate((("TH1", "TS_A"), ("TH2", "TS_B"), ("TH3", "TS_C"))):
    x0, yt = 281.94 + 27.94 * i, 139.7
    TH = s.sym("Device", "Thermistor_NTC", ref, "10k NTC", x0, 149.86, 0, {"1": f"TH_{net[-1]}", "2": "GND"},
               manual=("1",), fp="Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical")
    RS = s.sym("Device", "R", f"R{30 + i}", "1k", x0 + 7.62, yt, 90, {"1": f"TH_{net[-1]}", "2": net},
               manual=("1", "2"), fp=R0603, refpos=((x0 + 7.62, yt - 3.0), (x0 + 7.62, yt + 3.2)))
    CS = s.sym("Device", "C", f"C{30 + i}", "2n2", x0 + 15.24, 149.86, 0, {"1": net, "2": "GND"},
               manual=("1",), fp=C0603)
    s.wire(TH.p(1), (x0, yt), RS.p(1))
    s.wire(RS.p(2), (x0 + 20.32, yt)); s.label(net, (x0 + 20.32, yt), RIGHT)
    s.wire((x0 + 15.24, yt), CS.p(1)); s.junction((x0 + 15.24, yt))

# ----------------------------------------------------------------------------------------
# 5. Chip-to-processor signals
# ----------------------------------------------------------------------------------------
s.text("5. CHIP TO PROCESSOR", 368, 116, 1.8)
s.vpart("Device", "R", "R5", "4k7", 372.11, 147.32, "+3V3", "I2C_SCL", R0603)
s.vpart("Device", "R", "R6", "4k7", 384.81, 147.32, "+3V3", "I2C_SDA", R0603)
s.vpart("Device", "R", "R8", "100k", 397.51, 147.32, "BQ_RST", "GND", R0603)
s.vpart("Device", "C", "C10", "100n", 410.21, 147.32, "BQ_RST", "GND", C0603)

# ----------------------------------------------------------------------------------------
# 6. Permit loops
# ----------------------------------------------------------------------------------------
s.text("6. PERMIT LOOPS\nTwo loops run through all four modules to the main board: one permits\n"
       "charging, one permits discharging. This module keeps its part of a loop closed\n"
       "only while the chip reports no fault of that kind (DCHG or DDSG high) and the\n"
       "processor keeps toggling MCU_ALIVE. A stuck processor lets ALIVE decay in\n"
       "about 0.1 s and both loops open.", 275, 163, 1.8)
ya = 200.66
s.vpart("Device", "C", "C20", "100n", 284.48, ya, "MCU_ALIVE", "PUMP", C0603)
s.sym("Diode", "BAT54S", "D3", "BAT54S", 304.8, ya, 0, {"1": "GND", "3": "PUMP", "2": "ALIVE"}, fp=SOT23,
      refpos=((304.8, ya - 6.2), (304.8, ya - 3.8)))
s.vpart("Device", "C", "C21", "1u", 325.12, ya, "ALIVE", "GND", C0603)
s.vpart("Device", "R", "R12", "100k", 337.82, ya, "ALIVE", "GND", R0603)
s.vpart("Device", "R", "R10", "100k", 353.06, ya, "DDSG", "GND", R0603)
s.vpart("Device", "R", "R11", "100k", 365.76, ya, "DCHG", "GND", R0603)
for i, (fault, name, uand, rled, ussr, cdec) in enumerate((("DCHG", "CHG", "U5", "R9", "U3", "C22"),
                                                          ("DDSG", "DSG", "U6", "R13", "U7", "C23"))):
    yl = 233.68 + 35.56 * i
    UA = s.sym("74xGxx", "74LVC1G08", uand, "74LVC1G08", 299.72, yl, 0,
               {"1": fault, "2": "ALIVE", "5": "+3V3", "3": "GND", "4": f"{name}_DRV"}, manual=("4",), fp=SOT235,
               refpos=((307.5, yl - 9.5), (309.5, yl + 9.5)))
    RL = s.sym("Device", "R", rled, "390", 327.66, yl, 90, {"1": f"{name}_DRV", "2": f"{name}_LED"},
               manual=("1", "2"), fp=R0603)
    US = s.sym("Relay_SolidState", "TLP222A", ussr, "TLP241A", 349.25, yl + 2.54, 0,
               {"1": f"{name}_LED", "2": "GND", "4": f"{name}_IN", "3": f"{name}_OUT"}, manual=("1",), fp=SSR,
               refpos=((345.0, yl - 4.6), (349.25, yl + 9.8)))
    s.wire(UA.p(4), RL.p(1)); s.wire(RL.p(2), US.p(1))
    s.vpart("Device", "C", cdec, "100n", 381.0, yl, "+3V3", "GND", C0603)
s.text("CHG: charge-permit loop.  DSG: discharge-permit loop.\nU3 and U7 are solid-state relays: they conduct either way\n"
       "and isolate the data cable from the battery.", 318, 286, 1.5)

# ----------------------------------------------------------------------------------------
# 7. Processor
# ----------------------------------------------------------------------------------------
MX, MY = 447.04, 243.84
s.text("7. PROCESSOR\nReads the chip, reports over the data cable, drives the lights.\n"
       "Protection does not depend on it.", 405, 168, 1.8)
byname = {"VBAT": "+3V3", "VREF+": "+3V3", "VDD": "+3V3", "VSS": "GND", "PF0": "OSC_IN", "PF1": "OSC_OUT",
          "PF2": "NRST", "PA0": "BQ_ALERT", "PA1": "BQ_RST", "PA2": "MCU_ALIVE", "PA4": "LED_OK",
          "PA5": "LED_FAULT", "PA6": "GAUGE1", "PA7": "GAUGE2", "PB0": "GAUGE3", "PB1": "GAUGE4",
          "PB3": "ADDR0", "PB4": "ADDR1", "PB5": "BUTTON", "PB6": "I2C_SCL", "PB7": "I2C_SDA",
          "PB8": "CAN_RX", "PB9": "CAN_TX", "PA13": "SWDIO", "PA14": "SWCLK"}
key = s.lib("MCU_ST_STM32G0", "STM32G0B1CBTx")
mcu = {n: byname.get(pin["name"]) for n, pin in s.libpins[key].items()}
assert sum(v is not None for v in mcu.values()) == len(byname)
s.sym("MCU_ST_STM32G0", "STM32G0B1CBTx", "U2", "STM32G0B1CBT6", MX, MY, 0, mcu,
      fp="Package_QFP:LQFP-48_7x7mm_P0.5mm", refpos=((MX - 22.86, MY - 50.2), (MX + 16.5, MY - 50.2)))
s.vpart("Device", "C", "C5", "100n", 490.22, 185.42, "+3V3", "GND", C0603)
s.vpart("Device", "C", "C6", "4u7", 502.92, 185.42, "+3V3", "GND", C0805)
s.vpart("Device", "C", "C7", "100n", 515.62, 185.42, "NRST", "GND", C0603)
s.vpart("Device", "R", "R14", "10k", 528.32, 185.42, "SWCLK", "GND", R0603)
s.vpart("Device", "R", "R15", "1k", 541.02, 185.42, "+3V3", "SWD_VREF", R0603)
s.text("Programming header. Bench use only: it sits at battery\npotential. Firmware in service is loaded over the data cable.",
       497, 166, 1.5)
s.sym("Connector_Generic", "Conn_01x05", "J3", "SWD", 571.5, 190.5, 0,
      {"1": "NRST", "2": "SWD_VREF", "3": "SWDIO", "4": "SWCLK", "5": "GND"},
      fp="Connector_PinHeader_2.54mm:PinHeader_1x05_P2.54mm_Vertical", refpos=((572.5, 181.5), (572.5, 199.5)))
s.sym("Device", "Crystal", "Y1", "8 MHz", 515.62, 213.36, 0, {"1": "OSC_IN", "2": "OSC_OUT"},
      fp="Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm", refpos=((515.62, 208.6), (515.62, 218.2)))
s.vpart("Device", "C", "C24", "12p", 548.64, 213.36, "OSC_IN", "GND", C0603)
s.vpart("Device", "C", "C25", "12p", 561.34, 213.36, "OSC_OUT", "GND", C0603)

# ----------------------------------------------------------------------------------------
# 8. Lights
# ----------------------------------------------------------------------------------------
s.text("8. LIGHTS", 497, 230, 1.8)
rows = (("LED_OK", "green: healthy"), ("LED_FAULT", "red: fault"), ("GAUGE1", "green: 25 %"),
        ("GAUGE2", "green: 50 %"), ("GAUGE3", "green: 75 %"), ("GAUGE4", "green: 100 %"))
for i, (net, val) in enumerate(rows):
    y = 243.84 + 10.16 * i
    R = s.sym("Device", "R", f"R{20 + i}", "1k", 505.46, y, 90, {"1": net, "2": f"{net}_A"}, manual=("2",),
              fp=R0603, refpos=((505.46, y - 2.6), (505.46, y + 2.8)))
    L = s.sym("Device", "LED", f"D{20 + i}", val, 519.43, y, 180, {"2": f"{net}_A", "1": "GND"}, manual=("2",),
              fp=LED0805, refpos=((519.43, y - 3.2), (536.7, y - 1)))
    s.wire(R.p(2), L.p(2))

# ----------------------------------------------------------------------------------------
# 10. Button, wake, address
# ----------------------------------------------------------------------------------------
s.text("10. BUTTON, WAKE, MODULE ADDRESS\nPulling TS2 low wakes the chip from shutdown. SW1 does it by hand;\n"
       "U8 does it whenever the main board powers the data cable.", 395, 304, 1.8)
y = 330.2
s.sym("Switch", "SW_Push", "SW1", "wake / show charge", 408.94, y, 0, {"1": "SW_COM", "2": "GND"},
      fp="Button_Switch_SMD:SW_SPST_TL3342", refpos=((408.94, y - 6), (403.4, y + 3.4)))
s.sym("Diode", "BAT54C", "D6", "BAT54C", 439.42, y, 0, {"1": "BUTTON", "2": "TS2_W", "3": "SW_COM"}, fp=SOT23,
      refpos=((439.42, y - 6.2), (439.42, y - 3.8)))
s.vpart("Device", "R", "R16", "1k", 467.36, y, "TS2_WAKE", "TS2_W", R0603)
y = 363.22
s.vpart("Device", "R", "R17", "1k", 403.86, y, "+5V_BUS", "WAKE_A", R0603)
s.sym("Isolator", "LTV-817M", "U8", "LTV-817M", 429.26, y, 0,
      {"1": "WAKE_A", "2": "GND_BUS", "4": "TS2_W", "3": "GND"}, fp="Package_DIP:DIP-4_W10.16mm")
for i in range(2):
    xx = 408.94 + 33.02 * i
    s.sym("Jumper", "SolderJumper_2_Open", f"JP{2 + i}", f"address bit {i}", xx, 388.62, 0,
          {"1": f"ADDR{i}", "2": "GND"}, fp=SJ, refpos=((xx, 385.4), (xx - 5.5, 392.2)))

# ----------------------------------------------------------------------------------------
# 9. Isolated data link and connectors
# ----------------------------------------------------------------------------------------
s.text("9. ISOLATED DATA LINK\nThe right-hand side of U4, the contact side of U3 and U7 and the input side of U8 belong to the\n"
       "data cable, not to the battery. The 8-wire cable carries 5 V, ground, two data wires, the two\n"
       "permit loops and their return. IN faces the main board, OUT faces the next module; the two\n"
       "are keyed differently. The last module gets an end plug (see note 7).", 420, 24, 1.8)
s.sym(LIBFILE, "ISO1042", "U4", "ISO1042DWV", 439.42, 78.74, 0,
      {"1": "+3V3", "2": "CAN_TX", "3": "CAN_RX", "4": "GND", "8": "+5V_BUS", "7": "CANH", "6": "CANL",
       "5": "GND_BUS"}, fp="Package_SO:SOIC-8_7.5x5.85mm_P1.27mm", ds="https://www.ti.com/lit/ds/symlink/iso1042.pdf")
s.vpart("Device", "C", "C8", "100n", 424.18, 106.68, "+3V3", "GND", C0603)
s.vpart("Device", "C", "C9", "100n", 441.96, 106.68, "+5V_BUS", "GND_BUS", C0603)
s.vpart("Device", "C", "C27", "10u", 457.2, 106.68, "+5V_BUS", "GND_BUS", C0805)
s.sym("Diode", "SMAJ5.0A", "D4", "SMAJ5.0A", 472.44, 106.68, 270, {"1": "+5V_BUS", "2": "GND_BUS"},
      fp="Diode_SMD:D_SMA")
s.sym("Device", "D_TVS_Dual_AAC", "D5", "PESD2CAN", 497.84, 104.14, 0, {"1": "CANH", "2": "CANL", "3": "GND_BUS"},
      fp=SOT23, refpos=((497.84, 97.6), (497.84, 100.0)))
conn = lambda chg, dsg: {"1": "+5V_BUS", "2": "GND_BUS", "3": "CANH", "4": "CANL", "5": chg, "6": dsg,
                         "7": "LOOP_RTN", "8": "SPARE"}
s.sym("Connector_Generic", "Conn_01x08", "J1", "DATA IN", 541.02, 66.04, 0, conn("CHG_IN", "DSG_IN"), fp=MICROFIT8,
      refpos=((542.3, 55.2), (542.3, 80.0)))
s.sym("Connector_Generic", "Conn_01x08", "J2", "DATA OUT", 541.02, 101.6, 0, conn("CHG_OUT", "DSG_OUT"),
      fp=MICROFIT8, refpos=((542.3, 90.8), (542.3, 115.6)))
s.flag("+5V_BUS", 561.34, 60.96)
s.flag("GND_BUS", 574.04, 60.96)

# ----------------------------------------------------------------------------------------
# General notes
# ----------------------------------------------------------------------------------------
s.text("NOTES\n"
       "1. Revision 0.2, after four design reviews. Nothing here has been built or tested.\n"
       "2. The battery current does not pass through this board. Link bars carry it; this board only measures.\n"
       "3. U1 must be the BQ7695202 version: it starts with its 3.3 V output switched on.\n"
       "4. Balancing: the chip's internal switch pulls current through the 100 ohm input resistor and the\n"
       "   base resistor, which turns on the PNP transistor; it carries the 0.4 A. D1n1 protects the base.\n"
       "5. Chip settings, programmed on a fixture before the board is fitted and checked at every start:\n"
       "   cell map 0x807F (inputs 1 to 7 and 16); cell limits for this cell type; DCHG and DDSG as fault\n"
       "   outputs, high when healthy, driven at 3.3 V; HDQ and TS3 as temperature inputs, TS2 as wake\n"
       "   only; open-wire check on; charge pump off; neighbouring cells never balanced together.\n"
       "6. Clearance: the two sides of U3, U4, U7 and U8 need 8 mm of bare board between them.\n"
       "7. End plug for the last module's DATA OUT: 1 k from pin 5 to pin 7, 1 k from pin 6 to pin 7,\n"
       "   120 ohm from pin 3 to pin 4. The main board checks each loop for that 1 k.\n"
       "8. Harness: ring terminal, fuse within 30 mm of the ring (1 A, 125 V DC; 2 A for pin 1), lead cut\n"
       "   to reach only its own stud. Check with the test plug before fitting J10.",
       188, 296, 1.8)

s.write(os.path.join(HERE, PROJECT + ".kicad_sch"), "Battery module board, 8 cells", "0.2")
with open(os.path.join(HERE, "intended-netlist.json"), "w") as f:
    json.dump({k: sorted(v) for k, v in sorted(s.intent.items())}, f, indent=1)
print("parts:", len({r for v in s.intent.values() for r, _ in v}), " nets:", len(s.intent))
