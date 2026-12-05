#!/usr/bin/env python3
"""Write the files JLCPCB asks for: Gerber and drill zip, parts list (BOM) and placement list (CPL).

Run after make_pcb.py and route_pcb.py:  python3 make_jlcpcb.py
"""
import csv, os, re, shutil, subprocess, zipfile, collections
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
PCB = os.path.join(HERE, "..", "kicad", "battery-module.kicad_pcb")
OUT = os.path.join(HERE, "..", "jlcpcb")
TMP = os.path.join(HERE, "build", "fab")

# (value, footprint keyword) -> (LCSC number, maker's part, note). Numbers marked "checked" were read back
# from the LCSC catalogue on 2026-12-04 and matched the part wanted. Blank = choose in JLCPCB's part search.
PARTS = {
    ("100", "R_0603"): ("C22775", "0603WAF1000T5E", ""),
    ("47", "R_0603"): ("C23182", "0603WAF470JT5E", "out of stock when checked"),
    ("1k", "R_0603"): ("C21190", "0603WAF1001T5E", ""),
    ("10k", "R_0603"): ("C25804", "0603WAF1002T5E", ""),
    ("4k7", "R_0603"): ("C23162", "0603WAF4701T5E", ""),
    ("100k", "R_0603"): ("C25803", "0603WAF1003T5E", ""),
    ("390", "R_0603"): ("C23151", "0603WAF3900T5E", ""),
    ("10M", "R_0603"): ("C7250", "0603WAF1005T5E", ""),
    ("100n", "C_0603"): ("C14663", "CC0603KRX7R9BB104", ""),
    ("22n", "C_0603"): ("C21122", "CL10B223KB8NNNC", ""),
    ("1u", "C_0603"): ("C15849", "CL10A105KB8NNNC", ""),
    ("12p", "C_0603"): ("C38523", "CL10C120JB8NNNC", ""),
    ("2n2", "C_0603"): ("C1604", "0603B222K500NT", ""),
    ("220n", "C_0603"): ("C21120", "CL10B224KA8NNNC", "25 V"),
    ("4u7", "C_0805"): ("C1779", "CL21A475KAQNNNE", "25 V"),
    ("10u", "C_0805"): ("C15850", "CL21A106KAYNNNE", "25 V"),
    ("1u 50V", "C_0805"): ("C28323", "CL21B105KBFNNNE", "out of stock when checked"),
    ("16 2W", "R_2512"): ("C175246", "CRH2512F16R0E04Z", "out of stock when checked; any 16 ohm 1% 2 W 2512 will do"),
    ("220 1W", "R_2512"): ("", "220 ohm 5% 1 W 2512", "choose in the part search"),
    ("1N4148WS", "SOD-323"): ("C2128", "1N4148WS", ""),
    ("BAS21HT1G", "SOD-323"): ("C82466", "BAS21HT1G", ""),
    ("BAT54S", "SOT-23"): ("C47546", "BAT54S,215", ""),
    ("BAT54C", "SOT-23"): ("C37704", "BAT54C,215", ""),
    ("PESD2CAN", "SOT-23"): ("C75176", "PESD2CAN,215", ""),
    ("SMAJ5.0A", "D_SMA"): ("", "SMAJ5.0A", "choose in the part search"),
    ("green", "LED_0805"): ("C2297", "KT-0805G", ""),
    ("red", "LED_0805"): ("C84256", "NCD0805R1", ""),
    ("PBSS5240T", "SOT-23"): ("C426843", "PBSS5240T,215", ""),
    ("BCP56", "SOT-223"): ("C92221", "BCP56-16,115", ""),
    ("BQ7695202", "TQFP-48"): ("C3038665", "BQ7695202PFBR", "settings must be programmed before first use"),
    ("STM32G0B1CBT6", "LQFP-48"): ("C2847904", "STM32G0B1CBT6", "only 371 in stock when checked"),
    ("ISO1042DWV", "SOIC-8"): ("C2671714", "ISO1042DWVR", "out of stock when checked"),
    ("TLP241A", "SMDIP-4"): ("C2152214", "TLP241A(TP1,F", ""),
    ("74LVC1G08", "SOT-23-5"): ("C7666", "SN74LVC1G08DBVR", ""),
    ("8 MHz", "Crystal_SMD_3225"): ("C2682775", "X32258MOB4SI", "12 pF load; fit 18 pF in place of C24 and C25 for best accuracy"),
    ("wake / show charge", "SW_SPST_TL3342"): ("", "E-Switch TL3342F160QG", "choose in the part search"),
}
HAND = {   # through-hole parts: fitted by hand, or by JLCPCB's through-hole service at extra cost
    "J1": "Molex Micro-Fit 3.0 43045-0812 (8-way)", "J2": "Molex Micro-Fit 3.0 43045-0812 (8-way)",
    "J10": "Molex Micro-Fit 3.0 43045-1012 (10-way)", "J3": "Pin header 1 x 5, 2.54 mm (LCSC C492404). Bench use only",
    "TH1": "JST B2B-XH-A (LCSC C158012), for the temperature sensor lead", "TH2": "JST B2B-XH-A (LCSC C158012)",
    "TH3": "JST B2B-XH-A (LCSC C158012)", "U8": "LTV-817M optocoupler, wide-lead DIP-4",
}
# JLCPCB turns some packages differently from KiCad. These are the usual corrections (degrees added).
ROTATE = [(r"^SOT-23", 180), (r"^SOT-223", 180), (r"^SOIC-", 270), (r"^LQFP-", 270), (r"^TQFP-", 270)]


def run(*a):
    subprocess.run(a, check=True, capture_output=True)


def lookup(value, fp):
    for (v, key), data in PARTS.items():
        if key in fp and (value == v or (v in ("green", "red") and value.startswith(v))):
            return data
    return None


def main():
    shutil.rmtree(TMP, ignore_errors=True); os.makedirs(TMP); os.makedirs(OUT, exist_ok=True)
    layers = "F.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts"
    run("kicad-cli", "pcb", "export", "gerbers", "--layers", layers, "--no-protel-ext", "--subtract-soldermask", "-o", TMP + "/", PCB)
    run("kicad-cli", "pcb", "export", "drill", "--format", "excellon", "--excellon-units", "mm", "--excellon-separate-th",
        "-o", TMP + "/", PCB)
    with zipfile.ZipFile(os.path.join(OUT, "battery-module-gerbers.zip"), "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(os.listdir(TMP)):
            if f.endswith((".gbr", ".drl", ".gbrjob")):
                z.write(os.path.join(TMP, f), f)
    # parts
    root = ET.parse(os.path.join(HERE, "build", "netlist.xml")).getroot()
    comps = {c.get("ref"): (c.findtext("value"), c.findtext("footprint").split(":")[1]) for c in root.find("components")}
    groups = collections.OrderedDict(); missing = []
    for ref in sorted(comps, key=lambda r: (re.sub(r"\d", "", r), int(re.sub(r"\D", "", r) or 0))):
        value, fp = comps[ref]
        if ref in HAND or ref.startswith("JP"):
            continue
        data = lookup(value, fp)
        if data is None:
            missing.append(ref); data = ("", value, "not matched")
        groups.setdefault((value, fp, data), []).append(ref)
    with open(os.path.join(OUT, "bom-jlcpcb.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #", "Manufacturer part", "Quantity", "Note"])
        for (value, fp, data), refs in groups.items():
            w.writerow([value, ",".join(refs), fp, data[0], data[1], len(refs), data[2]])
    with open(os.path.join(OUT, "parts-to-fit-by-hand.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["Designator", "Part"])
        for ref, part in HAND.items():
            w.writerow([ref, part])
    # placement
    pos = os.path.join(TMP, "pos.csv")
    run("kicad-cli", "pcb", "export", "pos", "--format", "csv", "--units", "mm", "--side", "front", "--smd-only",
        "--use-drill-file-origin", "-o", pos, PCB)
    n = 0
    with open(pos) as f, open(os.path.join(OUT, "cpl-jlcpcb.csv"), "w", newline="") as g:
        w = csv.writer(g); w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for row in csv.DictReader(f):
            ref = row["Ref"]
            if ref in HAND or ref.startswith("JP") or ref not in comps:
                continue
            rot = float(row["Rot"])
            for pat, add in ROTATE:
                if re.match(pat, row["Package"]):
                    rot = (rot + add) % 360
            w.writerow([ref, "%.3fmm" % float(row["PosX"]), "%.3fmm" % float(row["PosY"]), "Top", "%g" % rot]); n += 1
    # pictures
    for side in ("top", "bottom"):
        try:
            run("kicad-cli", "pcb", "render", "--side", side, "--width", "1800", "--height", "1300", "--background", "opaque",
                "--zoom", "0.95", "-o", os.path.join(OUT, f"board-{side}.png"), PCB)
        except subprocess.CalledProcessError as e:
            print("render failed:", e.stderr.decode()[-200:])
    lines = sum(len(v) for v in groups.values())
    print("gerbers:", sorted(os.listdir(TMP))[:20])
    print("assembly lines:", len(groups), "parts:", lines, "placed:", n, "unmatched:", missing)
    print("without an LCSC number:", [(k[0], v) for k, v in groups.items() if not k[2][0]])


if __name__ == "__main__":
    main()
