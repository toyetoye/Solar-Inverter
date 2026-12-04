#!/usr/bin/env python3
"""Generate the first-pass schematic of the 8-cell battery module board.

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


LIBFILE = os.path.join(HERE, PROJECT + ".kicad_sym")
with open(LIBFILE, "w") as f:
    f.write('(kicad_symbol_lib (version 20241209) (generator "make_schematic") (generator_version "9.0")\n'
            + bq_symbol() + ')\n')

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
                    f'\t\t(comment 1 "First pass, generated by make_schematic.py. Not yet reviewed or built.")\n'
                    f'\t\t(comment 2 "8 x EVE LF280K cells in series, about 26 V. One of four modules in a 96 V pack."))\n'
                    f'\t(lib_symbols\n{libs}\n\t)\n' + "\n".join(self.items) + "\n"
                    f'\t(sheet_instances (path "/" (page "1")))\n\t(embedded_fonts no)\n)\n')


# Footprints
R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
R2512 = "Resistor_SMD:R_2512_6332Metric"
F1206 = "Fuse:Fuse_1206_3216Metric"
SOD323 = "Diode_SMD:D_SOD-323"
SOD123 = "Diode_SMD:D_SOD-123"
LED0805 = "LED_SMD:LED_0805_2012Metric"
SOT23 = "Package_TO_SOT_SMD:SOT-23"
PAD = "TestPoint:TestPoint_Pad_2.0x2.0mm"
MICROFIT6 = "Connector_Molex:Molex_Micro-Fit_3.0_43045-0612_2x03_P3.00mm_Vertical"
SJ = "Jumper:SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm"

s = Sch()

# ----------------------------------------------------------------------------------------
# 1. Cell connections: sense leads, fuses, reversed-cell lights, balancing, input filters
# ----------------------------------------------------------------------------------------
PITCH, Y0 = 38.1, 368.3
XJ, XF, XLED, XQ, XRIN, XG, XC, XD, XEND = 30.48, 45.72, 66.04, 96.52, 124.46, 134.62, 144.78, 154.94, 165.1


def vcname(n):
    return "VC16" if n == 8 else f"VC{n}"


s.text("1. CELL CONNECTIONS\nNine sense leads S0 to S8 come from the link bars. Each is fused on the board.\n"
       "Per cell: red light if the cell is fitted backwards, a balancing switch with 8 ohm load (about 0.4 A),\n"
       "and a filter and clamp in front of the monitor chip.", 25, 12, 1.8)

for n in range(9):
    y = Y0 - n * PITCH
    k = 100 + 10 * n
    J = s.sym("Connector_Generic", "Conn_01x01", f"J{k}", f"S{n} sense lead", XJ, y, 180,
              {"1": f"SENSE{n}"}, manual=("1",), fp=PAD, refpos=((XJ - 2, y - 3.2), (XJ - 2, y + 3.4)))
    F = s.sym("Device", "Fuse", f"F{k}", "1 A fast", XF, y, 90, {"1": f"SENSE{n}", "2": f"B{n}"},
              manual=("1", "2"), fp=F1206)
    RIN = s.sym("Device", "R", f"R{k}", "100", XRIN, y, 90, {"1": f"B{n}", "2": vcname(n)},
                manual=("1", "2"), fp=R0603)
    s.wire(J.p(1), F.p(1))
    s.wire(F.p(2), RIN.p(1))
    s.label(f"B{n}", (53.34, y), RIGHT)
    s.wire(RIN.p(2), (XEND, y))
    s.label(vcname(n), (XEND, y), RIGHT)
    if n == 0:
        continue
    yb = y + PITCH
    lo = f"B{n - 1}"
    # reversed-cell light
    RL = s.sym("Device", "R", f"R{k + 1}", "150", XLED, y + 10.16, 0, {"1": f"B{n}", "2": f"LEDK{n}"},
               manual=("1", "2"), fp=R0603)
    LD = s.sym("Device", "LED", f"D{k + 1}", "red", XLED, y + 24.13, 270,
               {"1": f"LEDK{n}", "2": lo}, manual=("1", "2"), fp=LED0805)
    s.wire((XLED, y), RL.p(1)); s.wire(RL.p(2), LD.p(1)); s.wire(LD.p(2), (XLED, yb))
    s.junction((XLED, y), (XLED, yb))
    # balancing switch and load
    Q = s.sym("Transistor_FET", "AO3401A", f"Q{k}", "P-FET 1.5 V drive", XQ, y + 12.7, 180,
              {"1": vcname(n), "2": f"B{n}", "3": f"BAL{n}"}, manual=("1", "2", "3"), fp=SOT23, shape="fet_l")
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
    s.wire(Q.p(1), (XG, y + 12.7), (XG, y)); s.junction((XG, y))
    # filter capacitor and clamp between neighbouring chip inputs
    C = s.sym("Device", "C", f"C{k}", "220n", XC, y + 19.05, 0, {"1": vcname(n), "2": vcname(n - 1)},
              manual=("1", "2"), fp=C0603)
    D = s.sym("Device", "D_Schottky", f"D{k + 2}", "BAT54WS", XD, y + 19.05, 270,
              {"1": vcname(n), "2": vcname(n - 1)}, manual=("1", "2"), fp=SOD323)
    for part, x in ((C, XC), (D, XD)):
        s.wire((x, y), part.p(1)); s.wire(part.p(2), (x, yb))
        s.junction((x, y), (x, yb))

# board supply leads: separate from the sense leads so supply current does not disturb the readings
yp = Y0 - 8 * PITCH - 25.4
J = s.sym("Connector_Generic", "Conn_01x01", "J190", "P+ supply lead", XJ, yp, 180, {"1": "PWR_P"}, manual=("1",),
          fp=PAD, refpos=((XJ - 2, yp - 3.2), (XJ - 2, yp + 3.4)))
F = s.sym("Device", "Fuse", "F190", "1 A fast", XF, yp, 90, {"1": "PWR_P", "2": "VTOP"}, manual=("1", "2"), fp=F1206)
s.wire(J.p(1), F.p(1)); s.wire(F.p(2), (XLED, yp)); s.label("VTOP", (XLED, yp), RIGHT)
yg = Y0 + 25.4
J = s.sym("Connector_Generic", "Conn_01x01", "J191", "P- supply lead", XJ, yg, 180, {"1": "PWR_N"}, manual=("1",),
          fp=PAD, refpos=((XJ - 2, yg - 3.2), (XJ - 2, yg + 3.4)))
F = s.sym("Device", "Fuse", "F191", "1 A fast", XF, yg, 90, {"1": "PWR_N", "2": "GND"}, manual=("1", "2"), fp=F1206)
DG = s.sym("Device", "D_Schottky", "D190", "BAT54WS", XLED, Y0 + 12.7, 270, {"1": "B0", "2": "GND"},
           manual=("1", "2"), fp=SOD323)
s.wire(J.p(1), F.p(1)); s.wire(F.p(2), (XQ, yg))
s.wire((XLED, Y0), DG.p(1)); s.wire(DG.p(2), (XLED, yg)); s.junction((XLED, Y0), (XLED, yg))
s.attach("GND", (XQ, yg), RIGHT)
s.text("P+ and P- power the board through their own leads.\nD190 keeps the chip ground within 0.3 V of cell 1 negative if F191 opens.",
       XQ + 12, yg - 4, 1.5)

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
           "31": "DCHG", "32": "DDSG", "29": None, "30": None, "21": "TS_A", "22": None, "23": "TS_B",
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
D1 = s.sym("Device", "D", "D1", "BAS21", 289.56, y, 180, {"2": "VTOP", "1": "BAT_D"}, manual=("1",), fp=SOD323)
R1 = s.sym("Device", "R", "R1", "100", 304.8, y, 90, {"1": "BAT_D", "2": "BAT"}, manual=("1", "2"), fp=R0603)
C1 = s.sym("Device", "C", "C1", "1u 50V", 314.96, y + 7.62, 0, {"1": "BAT", "2": "GND"}, manual=("1",), fp=C0805)
s.wire(D1.p(1), R1.p(1)); s.wire(R1.p(2), (327.66, y)); s.label("BAT", (327.66, y), RIGHT)
s.wire((314.96, y), C1.p(1)); s.junction((314.96, y))
y = 81.28
D2 = s.sym("Device", "D", "D2", "BAS21", 289.56, y, 180, {"2": "VTOP", "1": "REG_D"}, manual=("1",), fp=SOD323)
R3 = s.sym("Device", "R", "R3", "220 0.5W", 304.8, y, 90, {"1": "REG_D", "2": "REG_C"}, manual=("1", "2"),
           fp="Resistor_SMD:R_1206_3216Metric")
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
s.vpart("Device", "C", "C3", "2u2", 383.54, 55.88, "REG18", "GND", C0603)
s.vpart("Device", "C", "C4", "2u2", 396.24, 55.88, "+3V3", "GND", C0603)
s.flag("BAT", 370.84, 86.36)
s.flag("GND", 383.54, 86.36)

# ----------------------------------------------------------------------------------------
# 4. Temperature sensors, chip-to-processor signals
# ----------------------------------------------------------------------------------------
s.text("4. TEMPERATURE SENSORS\n10 k sensors on leads: two taped to cells,\none beside the balancing resistors.", 275, 118, 1.8)
for i, (ref, net) in enumerate((("TH1", "TS_A"), ("TH2", "TS_B"), ("TH3", "TS_C"))):
    s.vpart("Device", "Thermistor_NTC", ref, "10k NTC", 284.48 + 17.78 * i, 147.32, net, "GND",
            "Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical")
s.text("5. CHIP TO PROCESSOR", 345, 118, 1.8)
s.vpart("Device", "R", "R5", "4k7", 350.52, 147.32, "+3V3", "I2C_SCL", R0603)
s.vpart("Device", "R", "R6", "4k7", 363.22, 147.32, "+3V3", "I2C_SDA", R0603)
s.vpart("Device", "R", "R8", "100k", 375.92, 147.32, "BQ_RST", "GND", R0603)

# ----------------------------------------------------------------------------------------
# 6. Safety loop output
# ----------------------------------------------------------------------------------------
s.text("6. SAFETY LOOP\nThe loop runs through all four modules to the main board.\n"
       "This module keeps its part closed only while the chip reports\nno discharge fault (DDSG), no charge fault (DCHG)\n"
       "and the processor is alive (MCU_OK). Any one of the three\ngoing low opens the loop and the main board stops\n"
       "the battery stage.", 275, 166, 1.8)
R9 = s.sym("Device", "R", "R9", "330", 289.56, 198.12, 0, {"1": "+3V3", "2": "OPTO_A"}, manual=("2",), fp=R0603)
U3 = s.sym("Isolator", "LTV-817S", "U3", "LTV-817S", 304.8, 210.82, 0,
           {"1": "OPTO_A", "2": "LOOP_K1", "4": "LOOP_A", "3": "LOOP_B"}, manual=("1", "2"),
           fp="Package_DIP:SMDIP-4_W9.53mm")
s.wire(R9.p(2), (289.56, U3.p(1)[1]), U3.p(1))
yq = 223.52
Q2 = s.sym("Transistor_FET", "BSS138", "Q2", "BSS138", 287.02, yq, 0, {"1": "DDSG", "3": "LOOP_K1", "2": "LOOP_K2"},
           manual=("2", "3"), fp=SOT23, shape="fet_r")
Q3 = s.sym("Transistor_FET", "BSS138", "Q3", "BSS138", 287.02, yq + 15.24, 0,
           {"1": "DCHG", "3": "LOOP_K2", "2": "LOOP_K3"}, manual=("2", "3"), fp=SOT23, shape="fet_r")
Q4 = s.sym("Transistor_FET", "BSS138", "Q4", "BSS138", 287.02, yq + 30.48, 0,
           {"1": "MCU_OK", "3": "LOOP_K3", "2": "GND"}, manual=("3",), fp=SOT23, shape="fet_r")
s.wire(U3.p(2), (289.56, U3.p(2)[1]), Q2.p(3)); s.wire(Q2.p(2), Q3.p(3)); s.wire(Q3.p(2), Q4.p(3))
for i, net in enumerate(("DDSG", "DCHG", "MCU_OK")):
    s.vpart("Device", "R", f"R{10 + i}", "100k", 327.66 + 15.24 * i, 238.76, net, "GND", R0603)

# ----------------------------------------------------------------------------------------
# 7. Processor
# ----------------------------------------------------------------------------------------
MX, MY = 431.8, 215.9
s.text("7. PROCESSOR\nReads the chip, reports over the data cable, drives the lights.\n"
       "Protection does not depend on it.", 405, 166, 1.8)
mcu = {"4": "+3V3", "5": "GND", "6": "NRST", "30": "I2C_SCL", "31": "I2C_SDA", "32": "CAN_RX", "1": "CAN_TX",
       "24": "SWDIO", "25": "SWCLK", "7": "BQ_ALERT", "8": "BQ_RST", "9": "MCU_OK", "11": "LED_OK",
       "12": "LED_FAULT", "13": "GAUGE1", "14": "GAUGE2", "15": "GAUGE3", "16": "GAUGE4", "18": "BUTTON",
       "27": "ADDR0", "28": "ADDR1"}
key = s.lib("MCU_ST_STM32G0", "STM32G0B1KBTx")
for n in s.libpins[key]:
    mcu.setdefault(n, None)
s.sym("MCU_ST_STM32G0", "STM32G0B1KBTx", "U2", "STM32G0B1KBT6", MX, MY, 0, mcu,
      fp="Package_QFP:LQFP-32_7x7mm_P0.8mm", refpos=((MX - 22.86, MY - 26.6), (MX + 15.5, MY - 26.6)))
s.vpart("Device", "C", "C5", "100n", 474.98, 185.42, "+3V3", "GND", C0603)
s.vpart("Device", "C", "C6", "1u", 487.68, 185.42, "+3V3", "GND", C0603)
s.vpart("Device", "C", "C7", "100n", 500.38, 185.42, "NRST", "GND", C0603)
s.text("Programming header.\nNot isolated: it sits at battery potential.", 520, 172, 1.5)
s.sym("Connector_Generic", "Conn_01x04", "J3", "SWD", 541.02, 190.5, 180,
      {"1": "GND", "2": "SWCLK", "3": "SWDIO", "4": "+3V3"},
      fp="Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical",
      refpos=((536, 184), (536, 197)))

# ----------------------------------------------------------------------------------------
# 8. Lights, button, address
# ----------------------------------------------------------------------------------------
s.text("8. LIGHTS, BUTTON, MODULE ADDRESS", 480, 222, 1.8)
rows = (("LED_OK", "green: healthy"), ("LED_FAULT", "red: fault"), ("GAUGE1", "green: 25 %"),
        ("GAUGE2", "green: 50 %"), ("GAUGE3", "green: 75 %"), ("GAUGE4", "green: 100 %"))
for i, (net, val) in enumerate(rows):
    y = 236.22 + 10.16 * i
    R = s.sym("Device", "R", f"R{20 + i}", "1k", 492.76, y, 90, {"1": net, "2": f"{net}_A"}, manual=("2",),
              fp=R0603, refpos=((492.76, y - 2.6), (492.76, y + 2.8)))
    L = s.sym("Device", "LED", f"D{20 + i}", val, 506.73, y, 180, {"2": f"{net}_A", "1": "GND"}, manual=("2",),
              fp=LED0805, refpos=((506.73, y - 3.2), (524, y - 1)))
    s.wire(R.p(2), L.p(2))
y = 302.26
s.sym("Switch", "SW_Push", "SW1", "show charge level", 497.84, y, 0, {"1": "BUTTON", "2": "GND"},
      fp="Button_Switch_SMD:SW_SPST_TL3342", refpos=((497.84, y - 6), (492, y + 3.4)))
for i in range(2):
    yy = y + 12.7 + 10.16 * i
    s.sym("Jumper", "SolderJumper_2_Open", f"JP{2 + i}", f"address bit {i}", 497.84, yy, 0,
          {"1": f"ADDR{i}", "2": "GND"}, fp=SJ, refpos=((497.84, yy - 3.2), (492, yy + 3.6)))

# ----------------------------------------------------------------------------------------
# 9. Isolated data link and connectors
# ----------------------------------------------------------------------------------------
s.text("9. ISOLATED DATA LINK\nThe right-hand side of U4 and the output side of U3 belong to the data cable, not to the battery.\n"
       "The cable carries 5 V, ground, two data wires and the safety loop pair.\n"
       "IN faces the main board, OUT faces the next module. The last module gets an end plug\n"
       "that joins LOOP_B to LOOP_RTN, and has JP1 closed.", 420, 28, 1.8)
s.sym("Interface_CAN_LIN", "ISO1050DUB", "U4", "ISO1050DUB", 439.42, 78.74, 0,
      {"1": "+3V3", "2": "CAN_RX", "3": "CAN_TX", "4": "GND", "8": "+5V_BUS", "7": "CANH", "6": "CANL",
       "5": "GND_BUS"}, fp="Package_SO:SOP-8_6.62x9.15mm_P2.54mm")
s.vpart("Device", "C", "C8", "100n", 424.18, 106.68, "+3V3", "GND", C0603)
s.vpart("Device", "C", "C9", "100n", 441.96, 106.68, "+5V_BUS", "GND_BUS", C0603)
R13 = s.sym("Device", "R", "R13", "120", 469.9, 106.68, 90, {"1": "CANH", "2": "TERM"}, manual=("2",), fp=R0603)
JP1 = s.sym("Jumper", "SolderJumper_2_Open", "JP1", "end of line", 485.14, 106.68, 0, {"1": "TERM", "2": "CANL"},
            manual=("1",), fp=SJ, refpos=((485.14, 103.4), (485.14, 110.2)))
s.wire(R13.p(2), JP1.p(1))
conn = lambda loop: {"1": "+5V_BUS", "2": "GND_BUS", "3": "CANH", "4": "CANL", "5": loop, "6": "LOOP_RTN"}
s.sym("Connector_Generic", "Conn_01x06", "J1", "DATA IN", 535.94, 66.04, 0, conn("LOOP_A"), fp=MICROFIT6,
      refpos=((537.2, 57.5), (537.2, 77.5)))
s.sym("Connector_Generic", "Conn_01x06", "J2", "DATA OUT", 535.94, 99.06, 0, conn("LOOP_B"), fp=MICROFIT6,
      refpos=((537.2, 90.5), (537.2, 110.5)))
s.flag("+5V_BUS", 558.8, 63.5)
s.flag("GND_BUS", 571.5, 63.5)

# ----------------------------------------------------------------------------------------
# General notes
# ----------------------------------------------------------------------------------------
s.text("NOTES\n"
       "1. First pass for review. Nothing here has been built or tested.\n"
       "2. The battery current does not pass through this board. Link bars carry it; this board only measures.\n"
       "3. U1 must be the BQ7695202 version: it starts with its 3.3 V output switched on. The plain BQ76952 does not.\n"
       "4. Balancing: the chip's internal switch pulls about 15 mA through the 100 ohm input resistor, and that voltage\n"
       "   drop turns on the P-FET, which carries the 0.4 A. The FET must conduct fully at 1.3 V on its gate.\n"
       "5. Chip settings to be written at first power-up: eight cells (inputs 1 to 7 and 16), DCHG and DDSG as fault\n"
       "   outputs that are high when healthy, HDQ pin as a temperature input, balancing on neighbouring cells never together.\n"
       "6. Clearance: the two sides of U3 and U4 need 8 mm of bare board between them.",
       188, 300, 1.8)

s.write(os.path.join(HERE, PROJECT + ".kicad_sch"), "Battery module board, 8 cells", "0.1")
with open(os.path.join(HERE, "intended-netlist.json"), "w") as f:
    json.dump({k: sorted(v) for k, v in sorted(s.intent.items())}, f, indent=1)
print("parts:", len({r for v in s.intent.values() for r, _ in v}), " nets:", len(s.intent))
