"""Show that a board's spacing rules are live: put copper where it must not be, on a copy of the board, and
confirm KiCad's rule check objects each time.

    import prove_rules; prove_rules.prove(HERE, "stage", [("label", "F", x1, y1, x2, y2, "/NET", "text expected in the rule name"), ...])
"""
import json, os, shutil, subprocess
import pcbnew

OX, OY = 30.0, 30.0


def prove(here, name, probes):
    build = os.path.join(here, "build"); os.makedirs(build, exist_ok=True)
    ok = True
    for label, layer, x1, y1, x2, y2, net, expect in probes:
        dst = os.path.join(build, "probe.kicad_pcb")
        for ext in (".kicad_pcb", ".kicad_dru", ".kicad_pro"):
            shutil.copy(os.path.join(here, name + ext), os.path.join(build, "probe" + ext))
        b = pcbnew.LoadBoard(dst)
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(OX + x1), pcbnew.FromMM(OY + y1)))
        t.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(OX + x2), pcbnew.FromMM(OY + y2)))
        t.SetWidth(pcbnew.FromMM(0.25)); t.SetLayer({"F": pcbnew.F_Cu, "B": pcbnew.B_Cu}[layer]); t.SetNet(b.FindNet(net))
        b.Add(t); pcbnew.SaveBoard(dst, b)
        rep = os.path.join(build, "probe.json")
        subprocess.run(["kicad-cli", "pcb", "drc", "--severity-error", "--format", "json", "-o", rep, dst], capture_output=True)
        found = sorted({v["description"] for v in json.load(open(rep))["violations"] if expect.lower() in v["description"].lower()})
        print(f"  {'caught' if found else 'NOT CAUGHT'}: {label}" + (f"  ->  {found[0][:110]}" if found else ""))
        ok = ok and bool(found)
    for ext in (".kicad_pcb", ".kicad_dru", ".kicad_pro", ".json", ".kicad_prl"):
        p = os.path.join(build, "probe" + ext)
        if os.path.exists(p):
            os.remove(p)
    return ok
