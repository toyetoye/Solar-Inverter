#!/usr/bin/env python3
"""Schematic of one battery power stage (4.3 kW two-way isolated stage). The main unit uses three.

Run:  python3 make_schematic.py      then      python3 make_schematic.py --check
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "common"))
import schlib

R0603 = "Resistor_SMD:R_0603_1608Metric"; R0805 = "Resistor_SMD:R_0805_2012Metric"
R1206 = "Resistor_SMD:R_1206_3216Metric"; R2512 = "Resistor_SMD:R_2512_6332Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"; C0805 = "Capacitor_SMD:C_0805_2012Metric"
C1206 = "Capacitor_SMD:C_1206_3216Metric"; C1812 = "Capacitor_SMD:C_1812_4532Metric"
SOD123 = "Diode_SMD:D_SOD-123"; SMA = "Diode_SMD:D_SMA"; SOD323 = "Diode_SMD:D_SOD-323"
TO247 = "main-unit:TO-247-3_Vertical_Edge"
M5 = "MountingHole:MountingHole_5.3mm_M5_Pad_Via"; M4 = "MountingHole:MountingHole_4.3mm_M4_Pad_Via"
ELKO = "Capacitor_THT:CP_Radial_D18.0mm_P7.50mm"
FILM40 = "Capacitor_THT:C_Rect_L41.5mm_W31.0mm_P37.50mm_MKS4"
FILM27W20 = "Capacitor_THT:C_Rect_L31.5mm_W20.0mm_P27.50mm_MKS4"
FILM27W17 = "Capacitor_THT:C_Rect_L31.5mm_W17.0mm_P27.50mm_MKS4"

s = schlib.Sch("stage", "main-unit-stage")
s.power = ["BAT+", "BGND", "+12V_GD", "+3V3", "RAIL+", "RGND", "+15V_GD_R", "VB_C", "MID_C", "VB_D", "MID_D"]

# ------------------------------------------------------------------------------------------------
s.block("1. CONNECTIONS, BATTERY SIDE",
        "J1 goes to the control board by a 16-way ribbon no longer than 200 mm. The drive signals have a ground wire beside each.\n"
        "J5 to J8 are bolted lugs (M5) with nut and spring washer. Each must carry 70 A.\n"
        "J7 and J8 take the battery-side winding of the transformer. J3 and J4 take temperature sensors on leads (10 k NTC).")
s.part("Connector_Generic", "Conn_02x08_Odd_Even", "J1", "TO CONTROL",
       {"1": "+12V_GD", "2": "+12V_GD", "3": "BGND", "4": "BGND", "5": "LV_X", "6": "BGND", "7": "LV_XB", "8": "BGND",
        "9": "HV_Y", "10": "BGND", "11": "HV_YB", "12": "HV_EN_N", "13": "+3V3", "14": "I_SENSE",
        "15": "NTC_HS", "16": "NTC_TX"}, "Connector_IDC:IDC-Header_2x08_P2.54mm_Vertical")
s.part("Connector_Generic", "Conn_01x01", "J5", "BAT+", {"1": "BAT+"}, M5)
s.part("Connector_Generic", "Conn_01x01", "J6", "BAT-", {"1": "BGND"}, M5)
s.part("Connector_Generic", "Conn_01x01", "J7", "WINDING LV A", {"1": "XLV_A"}, M5)
s.part("Connector_Generic", "Conn_01x01", "J8", "WINDING LV B", {"1": "MID_B"}, M5)
s.part("Connector_Generic", "Conn_01x02", "J3", "NTC HEATSINK", {"1": "NTC_HS", "2": "BGND"},
       "Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical")
s.part("Connector_Generic", "Conn_01x02", "J4", "NTC TRANSFORMER", {"1": "NTC_TX", "2": "BGND"},
       "Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical")
for i, (sig, node) in enumerate((("LV_X", "IN_X"), ("LV_XB", "IN_XB"), ("HV_Y", "IN_Y"), ("HV_YB", "IN_YB"))):
    s.R(f"R{19 + i}", "10k", sig, "BGND", R0603)
    s.R(f"R{23 + i}", "100", sig, node, R0603)
    s.C(f"C{7 + i}", "100p", node, "BGND", C0603)

# ------------------------------------------------------------------------------------------------
s.block("2. BATTERY-SIDE BRIDGE",
        "Full bridge on the 80 to 117 V battery, two 200 V transistors in parallel in each of four positions.\n"
        "Q1 Q2: leg A high.  Q3 Q4: leg A low.  Q5 Q6: leg B high.  Q7 Q8: leg B low.\n"
        "LV_X switches on leg A high and leg B low; LV_XB switches on the other diagonal. Both low: everything off.\n"
        "The control board supplies the dead time. R48 to R51 and C46 to C49 are not fitted: fit them only if the\n"
        "measured turn-off spike passes 160 V.")
FET = "IRFP4668"
legs = (("A", "U1", "IN_X", "IN_XB", (1, 2), (3, 4)), ("B", "U2", "IN_XB", "IN_X", (5, 6), (7, 8)))
k = 0
for leg, u, hin, lin, hs, ls in legs:
    mid = f"MID_{leg}"
    s.part("Driver_FET", "IRS21867S", u, "IRS21867S",
           {"1": "+12V_GD", "2": hin, "3": lin, "4": "BGND", "5": f"LO_{leg}", "6": mid, "7": f"HO_{leg}", "8": f"VB_{leg}"},
           "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm")
    for q in hs:
        s.part("Transistor_FET", "IRFP4668PbF", f"Q{q}", FET, {"1": f"G{q}", "2": "BAT+", "3": mid}, TO247)
    for q in ls:
        s.part("Transistor_FET", "IRFP4668PbF", f"Q{q}", FET, {"1": f"G{q}", "2": mid, "3": "BGND"}, TO247)
    for q in hs:
        s.R(f"R{q}", "4R7", f"HO_{leg}", f"G{q}", R1206); s.R(f"R{8 + q}", "10k", f"G{q}", mid, R0603)
    for q in ls:
        s.R(f"R{q}", "4R7", f"LO_{leg}", f"G{q}", R1206); s.R(f"R{8 + q}", "10k", f"G{q}", "BGND", R0603)
    n = 1 if leg == "A" else 2
    s.D(f"D{2 * n - 1}", "15V", f"HO_{leg}", mid, SOD123, sym="D_Zener")
    s.D(f"D{2 * n}", "15V", f"LO_{leg}", "BGND", SOD123, sym="D_Zener")
    s.D(f"D{4 + n}", "ES1J", f"VB_{leg}", f"BS_{leg}", SMA)
    s.R(f"R{16 + n}", "2R2", "+12V_GD", f"BS_{leg}", R0805)
    s.C(f"C{n}", "1u 25V", f"VB_{leg}", mid, C0805)
    s.C(f"C{2 + n}", "10u 25V", "+12V_GD", "BGND", C1206)
    s.C(f"C{4 + n}", "100n", "+12V_GD", "BGND", C0603)
    # close decoupling of each leg, and the optional snubbers
    s.C(f"C{41 + 2 * n - 1}", "1u 250V", "BAT+", "BGND", C1812)
    s.C(f"C{41 + 2 * n}", "1u 250V", "BAT+", "BGND", C1812)
    s.R(f"R{47 + 2 * n - 1}", "10R 1W", "BAT+", f"SN_H{leg}", R2512, dnp=True)
    s.C(f"C{45 + 2 * n - 1}", "470p 250V", f"SN_H{leg}", mid, C1206, dnp=True)
    s.R(f"R{47 + 2 * n}", "10R 1W", mid, f"SN_L{leg}", R2512, dnp=True)
    s.C(f"C{45 + 2 * n}", "470p 250V", f"SN_L{leg}", "BGND", C1206, dnp=True)

# ------------------------------------------------------------------------------------------------
s.block("3. BATTERY-SIDE CAPACITORS AND WINDING PATH",
        "C31 C32: 40 uF 250 V film, each rated 15 A RMS or more. They carry most of the ripple.\n"
        "C27 to C30: 470 uF 160 V, low ESR, 105 C.   R45 to R47 drain the capacitors after the contactor opens (about 2 minutes).\n"
        "C33 to C36: 10 uF 250 V polypropylene in parallel, 40 uF in series with the winding. Together they carry\n"
        "60 A RMS at 50 kHz continuously (71 A for 1 s), so each needs a rating of 18 A RMS or more at 50 kHz.\n"
        "U5 reads the winding current including DC: 13.2 mV per amp around 1.65 V.")
for n in (27, 28, 29, 30):
    s.CP(f"C{n}", "470u 160V", "BAT+", "BGND", ELKO)
for n in (31, 32):
    s.C(f"C{n}", "40u 250V film", "BAT+", "BGND", FILM40)
for n in (45, 46, 47):
    s.R(f"R{n}", "100k", "BAT+", "BGND", R2512)
s.part("Sensor_Current", "ACS758xCB-100B-PFF", "U5", "ACS758LCB-100B",
       {"4": "MID_A", "5": "SEN_A", "1": "+3V3", "2": "BGND", "3": "I_RAW"}, "Sensor_Current:Allegro_CB_PFF")
s.C("C25", "100n", "+3V3", "BGND", C0603)
s.R("R44", "100", "I_RAW", "I_SENSE", R0603)
s.C("C26", "1n", "I_SENSE", "BGND", C0603)
for n in (33, 34, 35, 36):
    s.C(f"C{n}", "10u 250V PP", "SEN_A", "XLV_A", FILM27W20)

# ------------------------------------------------------------------------------------------------
s.block("4. RAIL-SIDE BRIDGE  (not isolated from the mains: treat as live)",
        "Full bridge on the 420 to 500 V rail, 650 V transistors with a fast body diode. Q9: leg C high. Q10: leg C low.\n"
        "Q11: leg D high. Q12: leg D low. HV_Y switches on leg C high and leg D low; HV_YB the other diagonal.\n"
        "U3 and U4 carry the drive signals across the isolation barrier (8 mm of clear board under them).\n"
        "Their input side is on the battery side; their output side is on the rail side. HV_EN_N must be pulled low to enable:\n"
        "with the ribbon unplugged, R43 holds both drivers off. R41 R42 set a minimum dead time of about 150 ns.")
HV = "650V 80mR fast-diode"
hv = (("C", "U3", "IN_Y", "IN_YB", 9, 10, 1), ("D", "U4", "IN_YB", "IN_Y", 11, 12, 2))
for leg, u, ina, inb, qh, ql, n in hv:
    mid = f"MID_{leg}"
    s.part("Driver_FET", "UCC21520DW", u, "UCC21520DW",
           {"1": ina, "2": inb, "3": "+3V3", "4": "BGND", "5": "HV_EN_N", "6": f"DT_{leg}", "7": None, "8": "+3V3",
            "9": "RGND", "10": f"OUT_L{leg}", "11": "+15V_GD_R", "12": None, "13": None,
            "14": mid, "15": f"OUT_H{leg}", "16": f"VB_{leg}"}, "main-unit:SOIC-16W_HV_8mm")
    s.part("Transistor_FET", "IRFP4668PbF", f"Q{qh}", HV, {"1": f"G{qh}", "2": "RAIL+", "3": mid}, TO247)
    s.part("Transistor_FET", "IRFP4668PbF", f"Q{ql}", HV, {"1": f"G{ql}", "2": mid, "3": "RGND"}, TO247)
    for q, out, ref in ((qh, f"OUT_H{leg}", mid), (ql, f"OUT_L{leg}", "RGND")):
        i = q - 9
        s.R(f"R{27 + i}", "10R", out, f"G{q}", R1206)
        s.D(f"D{7 + i}", "1N4148W", f"GOFF{q}", f"G{q}", SOD123)
        s.R(f"R{31 + i}", "2R2", f"GOFF{q}", out, R0805)
        s.R(f"R{35 + i}", "10k", f"G{q}", ref, R0603)
        s.D(f"D{11 + i}", "18V", f"G{q}", ref, SOD123, sym="D_Zener")
    s.D(f"D{14 + n}", "ES1J", f"VB_{leg}", f"BS_{leg}", SMA)
    s.R(f"R{38 + n}", "2R2", "+15V_GD_R", f"BS_{leg}", R0805)
    s.C(f"C{10 + n}", "1u 25V", f"VB_{leg}", mid, C0805)
    s.C(f"C{16 + n}", "100n", f"VB_{leg}", mid, C0603)
    s.C(f"C{12 + n}", "10u 25V", "+15V_GD_R", "RGND", C1206)
    s.C(f"C{14 + n}", "100n", "+15V_GD_R", "RGND", C0603)
    s.C(f"C{18 + n}", "100n", "+3V3", "BGND", C0603)
    s.R(f"R{40 + n}", "15k", f"DT_{leg}", "BGND", R0603)
    s.C(f"C{21 + n}", "2n2", f"DT_{leg}", "BGND", C0603)
s.R("R43", "10k", "+3V3", "HV_EN_N", R0603)
s.C("C21", "1u 25V", "+3V3", "BGND", C0805)
s.C("C24", "100p", "HV_EN_N", "BGND", C0603)

# ------------------------------------------------------------------------------------------------
s.block("5. RAIL-SIDE CAPACITORS AND CONNECTIONS  (live)",
        "C39: 10 uF 630 V film next to the bridge. C40 C41: close decoupling. The large rail capacitors are on the rail board.\n"
        "C37 C38: 2.2 uF 630 V polypropylene, 4.4 uF in series with the rail-side winding; 17 A RMS at 50 kHz between them.\n"
        "J11 and J12 take the rail-side winding. The 53 uH series inductor is wired in that lead, off the board.\n"
        "J2 brings the 15 V gate supply from the rail side of the control board. J9 to J12 are bolted lugs (M4).")
s.C("C39", "10u 630V film", "RAIL+", "RGND", FILM27W20)
s.C("C40", "100n 1kV", "RAIL+", "RGND", C1812)
s.C("C41", "100n 1kV", "RAIL+", "RGND", C1812)
s.C("C37", "2u2 630V PP", "MID_C", "XHV_C", FILM27W17)
s.C("C38", "2u2 630V PP", "MID_C", "XHV_C", FILM27W17)
s.part("Connector_Generic", "Conn_01x01", "J9", "RAIL+", {"1": "RAIL+"}, M4)
s.part("Connector_Generic", "Conn_01x01", "J10", "RAIL-", {"1": "RGND"}, M4)
s.part("Connector_Generic", "Conn_01x01", "J11", "WINDING HV C", {"1": "XHV_C"}, M4)
s.part("Connector_Generic", "Conn_01x01", "J12", "WINDING HV D", {"1": "MID_D"}, M4)
s.part("Connector_Generic", "Conn_01x02", "J2", "15V GATE SUPPLY", {"1": "+15V_GD_R", "2": "RGND"},
       "Connector_JST:JST_VH_B2P-VH-B_1x02_P3.96mm_Vertical")

OUT = os.path.join(HERE, "stage.kicad_sch")
if "--check" in sys.argv:
    sys.exit(0 if schlib.check(OUT) else 1)
s.write(OUT, "Battery power stage, 4.3 kW (one of three)", "0.1",
        ("Generated by make_schematic.py. Not built or tested. Connections are shown by net names.",
         "Battery side: 80 to 130 V. Rail side: up to 520 V and not isolated from the mains."))
