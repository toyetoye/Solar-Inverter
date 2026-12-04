#!/usr/bin/env python3
"""Compare the netlist KiCad reads from the drawing with the netlist the generator intended.

Run after make_schematic.py:  python3 check_netlist.py
"""
import json, os, re, subprocess, sys, tempfile

here = os.path.dirname(os.path.abspath(__file__))
out = os.path.join(tempfile.mkdtemp(), "netlist.net")
subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadsexpr", "-o", out,
                os.path.join(here, "battery-module.kicad_sch")], check=True, capture_output=True)
text = open(out).read()
drawn = {}
for blk in re.split(r'\(net \(code', text)[1:]:
    name = re.search(r'\(name "([^"]*)"', blk).group(1)
    nodes = re.findall(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"\)', blk)
    nodes = frozenset(n for n in nodes if not n[0].startswith("#"))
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
print(f"{len(intended)} intended nets, {len(drawn)} nets in the drawing:", "all match" if ok else "DIFFERENCES FOUND")
sys.exit(0 if ok else 1)
