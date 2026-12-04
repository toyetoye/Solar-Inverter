"""Write the files JLCPCB asks for, for one main-unit board: Gerber and drill zip, parts list (BOM), placement
list (CPL), the list of parts to fit by hand, and pictures.

    import jlcpcb; jlcpcb.export(HERE, "stage", hand={...})

Surface-mount parts go in the BOM and CPL for JLCPCB to fit. Through-hole parts go in the hand list.
"""
import collections, csv, os, re, shutil, subprocess, zipfile
import xml.etree.ElementTree as ET
import pcbnew

# (value, footprint keyword) -> (LCSC number, maker's part, note).
# Every number here was read back from the LCSC catalogue on 2026-12-04 and matched the part wanted.
# A blank number means: choose the part in JLCPCB's part search when uploading.
PARTS = {
    ("100", "R_0603"): ("C22775", "0603WAF1000T5E", ""),
    ("1k", "R_0603"): ("C21190", "0603WAF1001T5E", ""),
    ("10k", "R_0603"): ("C25804", "0603WAF1002T5E", ""),
    ("4k7", "R_0603"): ("C23162", "0603WAF4701T5E", ""),
    ("15k", "R_0603"): ("C22809", "0603WAF1502T5E", ""),
    ("100k", "R_0603"): ("C25803", "0603WAF1003T5E", ""),
    ("10R", "R_1206"): ("C17903", "1206W4F100JT5E", ""),
    ("2R2", "R_0805"): ("C17521", "0805W8F220KT5E", "out of stock when checked; any 2.2 ohm 1% 0805 will do"),
    ("100p", "C_0603"): ("C14858", "CL10C101JB8NNNC", "50 V C0G"),
    ("1n", "C_0603"): ("C1588", "CL10B102KB8NNNC", "50 V"),
    ("2n2", "C_0603"): ("C1604", "0603B222K500NT", "50 V"),
    ("22n", "C_0603"): ("C21122", "CL10B223KB8NNNC", ""),
    ("100n", "C_0603"): ("C14663", "CC0603KRX7R9BB104", "50 V"),
    ("1u", "C_0603"): ("C15849", "CL10A105KB8NNNC", ""),
    ("1u 25V", "C_0805"): ("C28323", "CL21B105KBFNNNE", "50 V part; out of stock when checked; any 1 uF 25 V X7R 0805 will do"),
    ("4u7", "C_0805"): ("C1779", "CL21A475KAQNNNE", "25 V"),
    ("10u", "C_0805"): ("C15850", "CL21A106KAYNNNE", "25 V"),
    ("10u 25V", "C_1206"): ("C13585", "CL31A106KBHNNNE", "50 V part"),
    ("1N4148W", "D_SOD-123"): ("C81598", "1N4148W", ""),
    ("1N4148WS", "SOD-323"): ("C2128", "1N4148WS", ""),
    ("BAT54S", "SOT-23"): ("C47546", "BAT54S,215", ""),
    ("BAT54C", "SOT-23"): ("C37704", "BAT54C,215", ""),
    ("PESD2CAN", "SOT-23"): ("C75176", "PESD2CAN,215", ""),
    ("74LVC1G08", "SOT-23-5"): ("C7666", "SN74LVC1G08DBVR", ""),
    ("green", "LED_0805"): ("C2297", "KT-0805G", ""),
    ("red", "LED_0805"): ("C84256", "NCD0805R1", ""),
    ("8 MHz", "Crystal_SMD_3225"): ("C2682775", "X32258MOB4SI", "12 pF load"),
}
# JLCPCB turns some packages differently from KiCad. The usual corrections (degrees added). The placement
# preview on JLCPCB's order page must still be checked part by part before paying.
ROTATE = [(r"^SOT-23", 180), (r"^SOT-223", 180), (r"^SOIC-", 270), (r"^LQFP-", 270), (r"^TQFP-", 270)]


def run(*a):
    subprocess.run(a, check=True, capture_output=True)


def lookup(value, fp, extra):
    for table in (extra, PARTS):
        for (v, key), data in table.items():
            if key in fp and value == v:
                return data
    return None


def export(here, name, hand=None, parts=None, makers=None):
    """hand: ref -> what to buy, for through-hole parts (anything not listed is described by its value).
    parts: extra (value, footprint keyword) -> (LCSC number, maker's part, note) for this board.
    makers: value -> maker's part wanted, for surface-mount lines that have no LCSC number yet."""
    hand = hand or {}; parts = parts or {}; makers = makers or {}
    pcb = os.path.join(here, name + ".kicad_pcb")
    out = os.path.join(here, "jlcpcb"); tmp = os.path.join(here, "build", "fab")
    shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp); os.makedirs(out, exist_ok=True)
    board = pcbnew.LoadBoard(pcb)
    inner = ",".join(f"In{i}.Cu" for i in range(1, board.GetCopperLayerCount() - 1))
    layers = "F.Cu," + (inner + "," if inner else "") + "B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts"
    run("kicad-cli", "pcb", "export", "gerbers", "--layers", layers, "--no-protel-ext", "--subtract-soldermask", "-o", tmp + "/", pcb)
    run("kicad-cli", "pcb", "export", "drill", "--format", "excellon", "--excellon-units", "mm", "--excellon-separate-th",
        "-o", tmp + "/", pcb)
    with zipfile.ZipFile(os.path.join(out, f"{name}-gerbers.zip"), "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(os.listdir(tmp)):
            if f.endswith((".gbr", ".drl", ".gbrjob")):
                z.write(os.path.join(tmp, f), f)
    gerbers = sorted(f for f in os.listdir(tmp) if f.endswith((".gbr", ".drl")))

    smd = {fp.GetReference() for fp in board.GetFootprints() if fp.GetAttributes() & pcbnew.FP_SMD}
    root = ET.parse(os.path.join(here, "build", "netlist.xml")).getroot()
    comps, dnp = {}, set()
    for c in root.find("components"):
        ref = c.get("ref")
        comps[ref] = (c.findtext("value"), c.findtext("footprint").split(":")[1])
        if any(p.get("name") == "dnp" for p in c.findall("property")):
            dnp.add(ref)
    order = lambda r: (re.sub(r"\d", "", r), int(re.sub(r"\D", "", r) or 0))
    groups = collections.OrderedDict(); by_hand = []
    for ref in sorted(comps, key=order):
        value, fp = comps[ref]
        if ref in dnp:
            continue
        if ref not in smd or ref in hand:
            by_hand.append((ref, hand.get(ref, value), fp)); continue
        data = lookup(value, fp, parts) or ("", makers.get(value, value), "choose in JLCPCB's part search")
        groups.setdefault((value, fp, data), []).append(ref)
    with open(os.path.join(out, "bom-jlcpcb.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #", "Manufacturer part", "Quantity", "Note"])
        for (value, fp, data), refs in groups.items():
            w.writerow([value, ",".join(refs), fp, data[0], data[1], len(refs), data[2]])
    with open(os.path.join(out, "parts-to-fit-by-hand.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["Designator", "Part", "Footprint"])
        for row in by_hand:
            w.writerow(row)
        for ref in sorted(dnp, key=order):
            w.writerow([ref, f"not fitted at first ({comps[ref][0]}): pads left empty for bench tuning", comps[ref][1]])

    pos = os.path.join(tmp, "pos.csv")
    run("kicad-cli", "pcb", "export", "pos", "--format", "csv", "--units", "mm", "--side", "front", "--smd-only",
        "--use-drill-file-origin", "-o", pos, pcb)
    placed = set()
    with open(pos) as f, open(os.path.join(out, "cpl-jlcpcb.csv"), "w", newline="") as g:
        w = csv.writer(g); w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for row in csv.DictReader(f):
            ref = row["Ref"]
            if ref in dnp or ref in hand or ref not in comps or ref not in smd:
                continue
            rot = float(row["Rot"])
            for pat, add in ROTATE:
                if re.match(pat, row["Package"]):
                    rot = (rot + add) % 360
            w.writerow([ref, "%.3fmm" % float(row["PosX"]), "%.3fmm" % float(row["PosY"]), "Top", "%g" % rot]); placed.add(ref)
    for side in ("top", "bottom"):
        try:
            run("kicad-cli", "pcb", "render", "--side", side, "--width", "2000", "--height", "1200", "--background", "opaque",
                "--zoom", "0.95", "-o", os.path.join(out, f"board-{side}.png"), pcb)
        except subprocess.CalledProcessError as e:
            print("render failed:", e.stderr.decode()[-200:])
    in_bom = {r for refs in groups.values() for r in refs}
    assert in_bom == placed, ("BOM and CPL disagree", sorted(in_bom ^ placed))
    bb = board.GetBoardEdgesBoundingBox()
    summary = dict(size=(round(pcbnew.ToMM(bb.GetWidth()), 1), round(pcbnew.ToMM(bb.GetHeight()), 1)),
                   layers=board.GetCopperLayerCount(), gerbers=gerbers, lines=len(groups), placed=len(placed),
                   with_number=sum(len(r) for k, r in groups.items() if k[2][0]),
                   no_number=[(k[0], k[1], len(r)) for k, r in groups.items() if not k[2][0]],
                   by_hand=len(by_hand), not_fitted=len(dnp))
    print(f"{name}: {summary['size'][0]} x {summary['size'][1]} mm, {summary['layers']} layers, {len(gerbers)} fabrication files; "
          f"{summary['placed']} parts for JLCPCB to fit in {summary['lines']} lines ({summary['with_number']} with a checked LCSC number), "
          f"{summary['by_hand']} to fit by hand, {summary['not_fitted']} not fitted")
    print("  without an LCSC number:", summary["no_number"])
    return summary
