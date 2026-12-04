#!/usr/bin/env python3
"""Schematic of the rail and solar board: the 4,800 uF rail capacitor bank and the two solar boost stages.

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
SOD123 = "Diode_SMD:D_SOD-123"
TO247 = "main-unit:TO-247-3_Vertical_Edge"
M5 = "MountingHole:MountingHole_5.3mm_M5_Pad_Via"; M4 = "MountingHole:MountingHole_4.3mm_M4_Pad_Via"
SNAP = "Capacitor_THT:CP_Radial_D35.0mm_P10.00mm_SnapIn"
FILM = "Capacitor_THT:C_Rect_L31.5mm_W20.0mm_P27.50mm_MKS4"
MOV = "Varistor:RV_Disc_D21.5mm_W6.3mm_P10mm"
XH2 = "Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical"

s = schlib.Sch("rail", "main-unit-rail")
s.power = ["RAIL+", "RGND", "RAIL_MID", "+15V_R", "+3V3", "PV1P", "PV2P", "PV1N", "PV2N", "SW1", "SW2", "BLD"]


def lug(ref, label, net, fp=M4):
    s.part("Connector_Generic", "Conn_01x01", ref, label, {"1": net}, fp)


def chain(prefix, first, top, out, n=5):
    """Five 330 k resistors in series from a high-voltage net to a measuring node: 500 V gives 3.0 V."""
    nodes = [top] + [f"{prefix}_{i}" for i in range(1, n)] + [out]
    for i in range(n):
        s.R(f"R{first + i}", "330k", nodes[i], nodes[i + 1], R1206)
    return first + n


# ------------------------------------------------------------------------------------------------
s.block("1. CONNECTION TO THE CONTROL BOARD",
        "Everything on this board is on the rail side: up to 520 V and not isolated from the mains. Treat it all as live.\n"
        "J1 goes to the rail side of the control board by a 20-way ribbon no longer than 200 mm.\n"
        "DRV_EN must be driven high to let the boost switches run: with the ribbon unplugged R3 and R4 hold them off.\n"
        "Measuring signals: 500 V on a solar input or the rail gives 3.0 V. 18 A in a string gives 1.8 V.")
s.part("Connector_Generic", "Conn_02x10_Odd_Even", "J1", "TO CONTROL",
       {"1": "+15V_R", "2": "+15V_R", "3": "RGND", "4": "RGND", "5": "PWM_PV1", "6": "RGND", "7": "PWM_PV2", "8": "RGND",
        "9": "BLEED_ON", "10": "DRV_EN", "11": "I_PV1", "12": "I_PV2", "13": "V_PV1", "14": "V_PV2", "15": "V_RAIL",
        "16": "V_MID", "17": "+3V3", "18": "NTC_HS", "19": "RGND", "20": "RGND"},
       "Connector_IDC:IDC-Header_2x10_P2.54mm_Vertical")
s.part("Connector_Generic", "Conn_01x02", "J2", "NTC HEATSINK", {"1": "NTC_HS", "2": "RGND"}, XH2)
s.C("C1", "10u 25V", "+15V_R", "RGND", C1206)
s.C("C2", "100n", "+3V3", "RGND", C0603)
s.R("R1", "10k", "PWM_PV1", "RGND", R0603); s.R("R2", "10k", "PWM_PV2", "RGND", R0603)
s.R("R3", "10k", "DRV_EN", "RGND", R0603); s.R("R4", "10k", "BLEED_ON", "RGND", R0603)

# ------------------------------------------------------------------------------------------------
s.block("2. RAIL CAPACITORS",
        "Sixteen 1,200 uF 315 V snap-in capacitors: C11 to C18 from the rail to the midpoint, C19 to C26 from the midpoint\n"
        "to rail negative. All eight midpoints are joined. 4,800 uF rated 630 V.\n"
        "R11 to R22 hold the midpoint at half the rail (100 k across each half, about 2.4 mA).\n"
        "With the bleed off they also drain the rail, but slowly: about 16 minutes to fall to a third. MEASURE BEFORE TOUCHING.\n"
        "J3 to J10 are bolted lugs (M5) for the output bridge board and the three battery stage boards.")
for i in range(8):
    s.CP(f"C{11 + i}", "1200u 315V", "RAIL+", "RAIL_MID", SNAP)
    s.CP(f"C{19 + i}", "1200u 315V", "RAIL_MID", "RGND", SNAP)
for i in range(3):
    s.R(f"R{11 + 2 * i}", "150k", "RAIL+", f"BALH{i + 1}", R1206); s.R(f"R{12 + 2 * i}", "150k", f"BALH{i + 1}", "RAIL_MID", R1206)
    s.R(f"R{17 + 2 * i}", "150k", "RAIL_MID", f"BALL{i + 1}", R1206); s.R(f"R{18 + 2 * i}", "150k", f"BALL{i + 1}", "RGND", R1206)
for i in range(4):
    lug(f"J{3 + i}", "RAIL+", "RAIL+", M5); lug(f"J{7 + i}", "RAIL-", "RGND", M5)
n = chain("VR", 23, "RAIL+", "V_RAIL_D")
s.R("R28", "10k", "V_RAIL_D", "RGND", R0603); s.C("C3", "1n", "V_RAIL_D", "RGND", C0603); s.R("R29", "100", "V_RAIL_D", "V_RAIL", R0603)
n = chain("VM", 30, "RAIL_MID", "V_MID_D")
s.R("R35", "10k", "V_MID_D", "RGND", R0603); s.C("C4", "1n", "V_MID_D", "RGND", C0603); s.R("R36", "100", "V_MID_D", "V_MID", R0603)

# ------------------------------------------------------------------------------------------------
s.block("3. RAIL BLEED",
        "Q3 switches an external resistor across the rail after shutdown: 1 k, 100 W, aluminium-clad, bolted to the case,\n"
        "wired between J11 and J12. It empties the rail in about 15 s. Peak 220 W, so it must not stay on with the rail fed.\n"
        "U2 drives Q3 from the control board's BLEED_ON signal. Its second half is not used.")
s.part("Driver_FET", "UCC27524D", "U2", "UCC27524D",
       {"1": "DRV_EN_BL", "2": "BLEED_ON", "3": "RGND", "4": "RGND", "5": None, "6": "+15V_R", "7": "G_BL", "8": "RGND"},
       "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm")
s.R("R37", "10k", "+15V_R", "DRV_EN_BL", R0603)
s.C("C5", "1u 25V", "+15V_R", "RGND", C0805)
s.R("R38", "47R", "G_BL", "G3", R0805); s.R("R39", "10k", "G3", "RGND", R0603)
s.D("D5", "18V", "G3", "RGND", SOD123, sym="D_Zener")
s.part("Transistor_FET", "IPD50R380CE", "Q3", "800V 2A MOSFET", {"1": "G3", "2": "BLD", "3": "RGND"}, "Package_TO_SOT_SMD:TO-252-2")
lug("J11", "BLEED RESISTOR +", "RAIL+"); lug("J12", "BLEED RESISTOR -", "BLD")

# ------------------------------------------------------------------------------------------------
s.block("4. SOLAR BOOST STAGES  (one per string, up to 500 V open circuit and 18 A)",
        "Each string: panel + to J(PV+), panel - to J(PV-). The 0.8 mH boost inductor is off the board, between the\n"
        "second PV+ lug and the SW lug. Q1 Q2: 650 V 50 A IGBT. D1 D3: 650 V 30 A silicon-carbide, two halves in one case.\n"
        "D2 D4: 600 V 30 A bypass diodes: they carry the string when its voltage is above the rail.\n"
        "The string current returns through a 2 milliohm resistor; U3 U4 amplify it 50 times.\n"
        "RV1 RV2 clip surges across each input. Protection to earth is on the AC board and at the array.")
s.part("Driver_FET", "UCC27524D", "U1", "UCC27524D",
       {"1": "DRV_EN", "2": "PWM_PV1", "3": "RGND", "4": "PWM_PV2", "5": "GD2", "6": "+15V_R", "7": "GD1", "8": "DRV_EN"},
       "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm")
s.C("C6", "1u 25V", "+15V_R", "RGND", C0805); s.C("C7", "10u 25V", "+15V_R", "RGND", C1206)
r, c, j = 40, 30, 13
for k in (1, 2):
    pvp, pvn, sw = f"PV{k}P", f"PV{k}N", f"SW{k}"
    s.part("Transistor_FET", "IRFP4668PbF", f"Q{k}", "650V 50A IGBT", {"1": f"G{k}", "2": sw, "3": "RGND"}, TO247)
    s.part("Device", "D_Dual_CommonCathode_AKA", f"D{2 * k - 1}", "650V 30A SiC", {"1": sw, "2": "RAIL+", "3": sw}, TO247)
    s.part("Device", "D_Dual_CommonCathode_AKA", f"D{2 * k}", "600V 30A", {"1": pvp, "2": "RAIL+", "3": pvp}, TO247)
    s.R(f"R{r}", "10R", f"GD{k}", f"G{k}", R1206); s.R(f"R{r + 1}", "10k", f"G{k}", "RGND", R0603)
    s.D(f"D{5 + k}", "18V", f"G{k}", "RGND", SOD123, sym="D_Zener")
    s.C(f"C{c}", "10u 630V film", pvp, pvn, FILM); s.C(f"C{c + 1}", "10u 630V film", pvp, pvn, FILM)
    s.C(f"C{c + 2}", "10u 630V film", "RAIL+", "RGND", FILM); s.C(f"C{c + 3}", "100n 1kV", "RAIL+", "RGND", C1812)
    s.part("Device", "Varistor", f"RV{k}", "550VDC 20mm", {"1": pvp, "2": pvn}, MOV)
    lug(f"J{j}", f"PV{k}+", pvp); lug(f"J{j + 1}", f"PV{k}+ TO INDUCTOR", pvp)
    lug(f"J{j + 2}", f"INDUCTOR {k} RETURN", sw); lug(f"J{j + 3}", f"PV{k}-", pvn)
    s.R(f"R{r + 2}", "2m 3W", "RGND", pvn, R2512)
    s.part("Amplifier_Current", "INA181", f"U{2 + k}", "INA181A2",
           {"1": f"I{k}_RAW", "2": "RGND", "3": "RGND", "4": pvn, "5": "RGND", "6": "+3V3"}, "Package_TO_SOT_SMD:SOT-23-6")
    s.C(f"C{c + 4}", "100n", "+3V3", "RGND", C0603)
    s.R(f"R{r + 3}", "100", f"I{k}_RAW", f"I_PV{k}", R0603); s.C(f"C{c + 5}", "1n", f"I_PV{k}", "RGND", C0603)
    chain(f"VP{k}", r + 4, pvp, f"V_PV{k}_D")
    s.R(f"R{r + 9}", "10k", f"V_PV{k}_D", "RGND", R0603); s.C(f"C{c + 6}", "1n", f"V_PV{k}_D", "RGND", C0603)
    s.R(f"R{r + 10}", "100", f"V_PV{k}_D", f"V_PV{k}", R0603)
    r += 11; c += 7; j += 4

OUT = os.path.join(HERE, "rail.kicad_sch")
if "--check" in sys.argv:
    sys.exit(0 if schlib.check(OUT) else 1)
s.write(OUT, "Rail capacitor bank and solar boost stages", "0.1",
        ("Generated by make_schematic.py. Not built or tested. Connections are shown by net names.",
         "All of this board is on the rail side: up to 520 V and not isolated from the mains."))
