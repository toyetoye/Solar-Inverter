"""Small helpers for reading KiCad symbol libraries and writing a schematic file."""
import os, re

SYMDIR = "/usr/share/kicad/symbols"

def _block(text, start):
    """Return the balanced-parenthesis block starting at text[start] == '('."""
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

def load_symbol(lib, name, libname=None):
    """Return (text for lib_symbols, pins) for a symbol; derived symbols are flattened."""
    text = _libtext(lib)
    libname = libname or os.path.splitext(os.path.basename(lib))[0]
    i = text.index(f'\n\t(symbol "{name}"') + 1
    blk = _block(text, i + 1 - 1 + 0) if text[i] == "(" else _block(text, text.index("(", i))
    m = re.search(r'\(extends "([^"]+)"\)', blk)
    if m:
        base = m.group(1)
        j = text.index(f'\n\t(symbol "{base}"') + 1
        bblk = _block(text, text.index("(", j))
        # the derived symbol keeps its own properties and takes graphics and pins from the base
        def props(b):
            out, i = [], 0
            while True:
                i = b.find('(property "', i)
                if i < 0:
                    return out
                pb = _block(b, i)
                out.append((i, pb))
                i += len(pb)
        own = props(blk)
        bblk = bblk.replace(f'(symbol "{base}"', f'(symbol "{name}"', 1).replace(f'"{base}_', f'"{name}_')
        base_props = props(bblk)
        first = base_props[0][0]
        for i, pb in reversed(base_props):
            bblk = bblk[:i] + bblk[i + len(pb):]
        bblk = bblk[:first] + "\n\t\t".join(pb for _, pb in own) + bblk[first:]
        blk = bblk
    out = blk.replace(f'(symbol "{name}"', f'(symbol "{libname}:{name}"', 1)
    pins = []
    for p in re.split(r'\(pin ', blk)[1:]:
        mt = re.match(r'(\w+) (\w+)\s*\(at ([-\d.]+) ([-\d.]+)(?: (\d+))?\)', p)
        if not mt: continue
        nm = re.search(r'\(name "([^"]*)"', p); nb = re.search(r'\(number "([^"]*)"', p)
        if not nb: continue
        pins.append({"type": mt.group(1), "x": float(mt.group(3)), "y": float(mt.group(4)),
                     "angle": int(mt.group(5) or 0), "name": nm.group(1), "number": nb.group(1)})
    return out, pins

if __name__ == "__main__":
    for lib, name in [("Device", "R"), ("Device", "C"), ("Device", "Fuse"), ("Device", "LED"), ("Device", "D"),
                      ("Device", "D_Schottky"), ("Device", "Q_PMOS"), ("Device", "Q_NMOS"), ("Device", "Thermistor_NTC"),
                      ("Transistor_BJT", "BCP56"), ("Isolator", "LTV-817S"), ("Interface_CAN_LIN", "ISO1050DUB"),
                      ("Connector_Generic", "Conn_01x01"), ("Connector_Generic", "Conn_01x04"), ("Connector_Generic", "Conn_01x06"),
                      ("Switch", "SW_Push"), ("Jumper", "SolderJumper_2_Open"), ("power", "PWR_FLAG")]:
        try:
            t, pins = load_symbol(lib, name)
            print(lib, name, len(t), [(p["number"], p["name"], p["type"], p["x"], p["y"], p["angle"]) for p in pins])
        except Exception as e:
            print(lib, name, "ERROR", e)
