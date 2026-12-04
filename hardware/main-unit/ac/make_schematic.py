#!/usr/bin/env python3
"""Schematic of the AC board: output filter, the three switched outputs, current and voltage measuring on the AC side,
the panel insulation test and the relay coil drivers.

Run:  python3 make_schematic.py      then      python3 make_schematic.py --check
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "common"))
import schlib

R0603 = "Resistor_SMD:R_0603_1608Metric"; R1206 = "Resistor_SMD:R_1206_3216Metric"; R2512 = "Resistor_SMD:R_2512_6332Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"; C1206 = "Capacitor_SMD:C_1206_3216Metric"
SMA = "Diode_SMD:D_SMA"; SOT23 = "Package_TO_SOT_SMD:SOT-23"; SOIC8 = "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm"
M5 = "MountingHole:MountingHole_5.3mm_M5_Pad_Via"; M4 = "MountingHole:MountingHole_4.3mm_M4_Pad_Via"
X2 = "Capacitor_THT:C_Rect_L41.5mm_W24.0mm_P37.50mm_MKS4"
MOV = "Varistor:RV_Disc_D21.5mm_W6.3mm_P10mm"
AXIAL = "Resistor_THT:R_Axial_DIN0414_L11.9mm_D4.5mm_P15.24mm_Horizontal"
XH2 = "Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical"; XH6 = "Connector_JST:JST_XH_B6B-XH-A_1x06_P2.50mm_Vertical"
VH2 = "Connector_JST:JST_VH_B2P-VH_1x02_P3.96mm_Vertical"
HALL = "Sensor_Current:Allegro_CB_PFF"

s = schlib.Sch("ac", "main-unit-ac")
s.power = ["+3V3", "RGND", "V_COIL", "BUS_N", "LA", "GL", "DAMP", "PE", "RAILS", "GS_L", "GS_N", "MID_L", "MID_N",
           "O1", "O2", "O3", "O1R", "O2R", "O3R"]      # BUS_L is driven by U5's supply pin


def lug(ref, label, net, fp=M5):
    s.part("Connector_Generic", "Conn_01x01", ref, label, {"1": net}, fp)


def chain(prefix, first, top, out, n=6):
    """Six 330 k resistors in series from a mains conductor to an amplifier input."""
    nodes = [top] + [f"{prefix}{i}" for i in range(1, n)] + [out]
    for i in range(n):
        s.R(f"R{first + i}", "330k", nodes[i], nodes[i + 1], R1206)


# ------------------------------------------------------------------------------------------------
s.block("1. CONNECTION TO THE CONTROL BOARD",
        "Everything on this board except the earth terminal is live: it is joined to the mains and to the rail.\n"
        "J1 goes to the rail side of the control board by a 34-way ribbon no longer than 200 mm.\n"
        "Relay commands are active high and may be pulsed to hold a relay at reduced current. With the ribbon unplugged\n"
        "every relay is off. J2 brings the 12 V relay supply; the control board removes it when its processor stops.")
s.part("Connector_Generic", "Conn_02x17_Odd_Even", "J1", "TO CONTROL",
       {"1": "+3V3", "2": "+3V3", "3": "RGND", "4": "RGND", "5": "K1_ON", "6": "K2_ON", "7": "K3_ON", "8": "KGA_ON",
        "9": "KGB_ON", "10": "KNE_ON", "11": "KPRE_ON", "12": "ISO_TEST", "13": "NE_MON", "14": "SH_DIAG", "15": "RGND",
        "16": "RGND", "17": "I_O1", "18": "RGND", "19": "I_O2", "20": "RGND", "21": "I_O3", "22": "RGND", "23": "I_GRID",
        "24": "RGND", "25": "ISH_P", "26": "ISH_N", "27": "V_BUS", "28": "VREF", "29": "V_MID", "30": "RGND",
        "31": "V_GRID", "32": "V_PE", "33": "NTC_L1", "34": "NTC_L2"},
       "Connector_IDC:IDC-Header_2x17_P2.54mm_Vertical")
s.part("Connector_Generic", "Conn_01x02", "J2", "RELAY SUPPLY 12V", {"1": "V_COIL", "2": "RGND"}, VH2)
s.part("Connector_Generic", "Conn_01x02", "J5", "NTC INDUCTOR 1", {"1": "NTC_L1", "2": "RGND"}, XH2)
s.part("Connector_Generic", "Conn_01x02", "J6", "NTC INDUCTOR 2", {"1": "NTC_L2", "2": "RGND"}, XH2)
s.C("C1", "10u 25V", "+3V3", "RGND", C1206); s.C("C2", "100n", "+3V3", "RGND", C0603)
s.CP("C3", "100u 25V", "V_COIL", "RGND", "Capacitor_THT:CP_Radial_D6.3mm_P2.50mm"); s.C("C4", "100n", "V_COIL", "RGND", C0603)

# ------------------------------------------------------------------------------------------------
s.block("2. BRIDGE INPUT, SHUNT AND FILTER",
        "J10 and J13 take the two filter inductors (0.35 mH each, mounted off the board). R60 and R61 in parallel make a\n"
        "1 milliohm shunt in the live line; U5 measures it for the DC part of the output current. U5 makes its own\n"
        "floating supply, so its left half rides on the live line. 90 A gives 0.74 V between ISH_P and ISH_N.\n"
        "C40 and C41 are the filter capacitor (9.4 uF). C42 to C45 with the 3.3 ohm 25 W resistor between J20 and J16\n"
        "(bolted to the chassis) are the damping branch. RV1 takes the spike when a house breaker opens under load.")
lug("J10", "INDUCTOR L", "LA"); lug("J13", "INDUCTOR N", "BUS_N"); lug("J12", "AC BUS L (SPARE)", "BUS_L")
s.R("R60", "2m 3W", "LA", "BUS_L", R2512); s.R("R61", "2m 3W", "LA", "BUS_L", R2512)
s.R("R62", "10R", "LA", "SH_INP", R1206); s.R("R63", "10R", "BUS_L", "SH_INN", R1206); s.C("C5", "22n", "SH_INP", "SH_INN", C0603)
s.part("Isolator_Analog", "AMC3330", "U5", "AMC3301",
       {"1": "SH_HIN", "2": "BUS_L", "3": "SH_HIN", "4": None, "5": "SH_HLDO", "6": "SH_INP", "7": "SH_INN", "8": "BUS_L",
        "9": "RGND", "10": "ISH_N", "11": "ISH_P", "12": "+3V3", "13": "SH_LDO", "14": "SH_DIAG", "15": "RGND", "16": "SH_LDO"},
       "main-unit:SOIC-16W_HV_8mm")
s.C("C6", "100n", "SH_HIN", "BUS_L", C0603); s.C("C7", "1u", "SH_HIN", "BUS_L", C0603)
s.C("C8", "100n", "SH_HLDO", "BUS_L", C0603); s.C("C9", "1u", "SH_HLDO", "BUS_L", C0603)
s.C("C10", "100n", "SH_LDO", "RGND", C0603); s.C("C11", "1u", "SH_LDO", "RGND", C0603)
s.C("C12", "100n", "+3V3", "RGND", C0603); s.C("C13", "1u", "+3V3", "RGND", C0603)
s.R("R64", "10k", "+3V3", "SH_DIAG", R0603)
for i in range(2):
    s.C(f"C{40 + i}", "4u7 310VAC X2", "BUS_L", "BUS_N", X2)
for i in range(4):
    s.C(f"C{42 + i}", "4u7 310VAC X2", "BUS_L", "DAMP", X2)
lug("J20", "DAMPING RESISTOR", "DAMP", M4); lug("J16", "N TO DAMPING RESISTOR", "BUS_N")
s.part("Device", "Varistor", "RV1", "300VAC 20mm", {"1": "BUS_L", "2": "BUS_N"}, MOV)

# ------------------------------------------------------------------------------------------------
s.block("3. THE THREE OUTPUTS",
        "Each output: a 33 A relay with a contact gap of 1.5 mm or more, then a current sensor, then the terminal. The fuses\n"
        "(16 A, 20 A, 32 A) are in holders off the board, between the terminal and the house wiring. The neutral of all three\n"
        "outputs returns to J15. Sensor output: half the supply at zero, 26 mV per amp (U1 to U3).")
for k in (1, 2, 3):
    s.part("Relay", "Panasonic_ALFG2PF12", f"K{k}", "ALFG2PF12",
           {"A1": f"K{k}_C", "A2": "V_COIL", "11": "BUS_L", "14": f"O{k}R"}, "Relay_THT:Relay_SPST_Panasonic_ALFG_FormA")
    s.part("Sensor_Current", "ACS758xCB-050B-PFF", f"U{k}", "ACS758LCB-050B",
           {"4": f"O{k}", "5": f"O{k}R", "1": "+3V3", "2": "RGND", "3": f"IO{k}_RAW"}, HALL)
    s.C(f"C{13 + k}", "100n", "+3V3", "RGND", C0603)
    s.R(f"R{20 + k}", "100", f"IO{k}_RAW", f"I_O{k}", R0603); s.C(f"C{16 + k}", "1n", f"I_O{k}", "RGND", C0603)
    lug(f"J{16 + k}", f"OUTPUT {k} L", f"O{k}")
lug("J15", "OUTPUTS N", "BUS_N")

# ------------------------------------------------------------------------------------------------
s.block("4. GRID INPUT",
        "The four grid relays, the neutral-to-earth relay, the grid fuse and the start-up limiter are mounted off the board.\n"
        "The grid live arrives at J11 after the relays and passes U4 (13 mV per amp); the grid neutral lands on J14.")
lug("J11", "GRID L (AFTER RELAYS)", "GL"); lug("J14", "GRID N (AFTER RELAYS)", "BUS_N")
s.part("Sensor_Current", "ACS758xCB-100B-PFF", "U4", "ACS758LCB-100B",
       {"4": "GL", "5": "BUS_L", "1": "+3V3", "2": "RGND", "3": "IG_RAW"}, HALL)
s.C("C20", "100n", "+3V3", "RGND", C0603)
s.R("R24", "100", "IG_RAW", "I_GRID", R0603); s.C("C21", "1n", "I_GRID", "RGND", C0603)

# ------------------------------------------------------------------------------------------------
s.block("5. VOLTAGE MEASURING",
        "Three identical channels: the AC bus, the point between the two pairs of grid relays, and the grid itself.\n"
        "Each line goes through six 330 k resistors (2 megohm). Output = VREF + (L - N) / 421, so 325 V peak gives 0.77 V\n"
        "and the range is +-650 V. Thin fused leads bring the grid and mid-relay points to J21 to J24.\n"
        "VREF is half the 3.3 V supply and also goes to the control board.")
for ref, label, net in (("J21", "SENSE: BETWEEN RELAYS L", "MID_L"), ("J22", "SENSE: BETWEEN RELAYS N", "MID_N"),
                        ("J23", "SENSE: GRID L", "GS_L"), ("J24", "SENSE: GRID N", "GS_N")):
    lug(ref, label, net, M4)
s.R("R90", "10k", "+3V3", "VREF_IN", R0603); s.R("R91", "10k", "VREF_IN", "RGND", R0603); s.C("C22", "1u", "VREF_IN", "RGND", C0603)
s.part("Amplifier_Operational", "MCP6002-xSN", "U6", "MCP6002",
       {"3": "VM_P", "2": "VM_M", "1": "VM_O", "5": "VG_P", "6": "VG_M", "7": "VG_O", "8": "+3V3", "4": "RGND"}, SOIC8)
s.part("Amplifier_Operational", "MCP6002-xSN", "U7", "MCP6002",
       {"3": "VB_P", "2": "VB_M", "1": "VB_O", "5": "VREF_IN", "6": "VREF", "7": "VREF", "8": "+3V3", "4": "RGND"}, SOIC8)
s.C("C23", "100n", "+3V3", "RGND", C0603); s.C("C24", "100n", "+3V3", "RGND", C0603)
for i, (tag, live, neutral, out) in enumerate((("VB", "BUS_L", "BUS_N", "V_BUS"), ("VM", "MID_L", "MID_N", "V_MID"),
                                               ("VG", "GS_L", "GS_N", "V_GRID"))):
    chain(f"{tag}_L", 101 + 12 * i, live, f"{tag}_P"); chain(f"{tag}_N", 107 + 12 * i, neutral, f"{tag}_M")
    s.R(f"R{137 + 2 * i}", "4k7", f"{tag}_P", "VREF", R0603); s.C(f"C{25 + 2 * i}", "1n", f"{tag}_P", "VREF", C0603)
    s.R(f"R{138 + 2 * i}", "4k7", f"{tag}_M", f"{tag}_O", R0603); s.C(f"C{26 + 2 * i}", "1n", f"{tag}_M", f"{tag}_O", C0603)
    s.R(f"R{143 + i}", "100", f"{tag}_O", out, R0603)

# ------------------------------------------------------------------------------------------------
s.block("6. PANEL INSULATION TEST",
        "Earth (J26) is tied to the rail only through 2 megohm strings of high-voltage resistors. R70 and R71 pull earth\n"
        "toward the rail positive (J25, a thin fused lead from the rail board). R72 and R73 with R76 measure the earth\n"
        "voltage: 500 V gives 2.49 V on V_PE. ISO_TEST adds R74 and R75 from earth to rail negative. Comparing V_PE with\n"
        "and without them gives the leakage from the panels to earth on both sides. Q11 is off without the 12 V supply.")
lug("J26", "EARTH", "PE", M4); lug("J25", "SENSE: RAIL POSITIVE", "RAILS", M4)
s.R("R70", "1M 3.5kV", "RAILS", "ISO_A1", AXIAL); s.R("R71", "1M 3.5kV", "ISO_A1", "PE", AXIAL)
s.R("R72", "1M 3.5kV", "PE", "ISO_M1", AXIAL); s.R("R73", "1M 3.5kV", "ISO_M1", "VPE_DIV", AXIAL)
s.R("R74", "1M 3.5kV", "PE", "ISO_B1", AXIAL); s.R("R75", "1M 3.5kV", "ISO_B1", "ISO_B2", AXIAL)
s.R("R76", "10k", "VPE_DIV", "RGND", R0603); s.C("C31", "1n", "VPE_DIV", "RGND", C0603)
s.part("Diode", "BAT54S", "D9", "BAT54S", {"1": "RGND", "2": "+3V3", "3": "VPE_DIV"}, SOT23)
s.R("R77", "100", "VPE_DIV", "V_PE", R0603)
s.part("Transistor_FET", "IPD50R380CE", "Q11", "800V 2A MOSFET", {"1": "ISO_G", "2": "ISO_B2", "3": "RGND"}, "Package_TO_SOT_SMD:TO-252-2")
s.R("R8", "10k", "ISO_TEST", "RGND", R0603)
s.part("Transistor_FET", "AO3400A", "Q9", "AO3400A", {"1": "ISO_TEST", "3": "ISO_N", "2": "RGND"}, SOT23)
s.R("R19", "10k", "+3V3", "ISO_N", R0603)
s.part("Transistor_FET", "AO3400A", "Q10", "AO3400A", {"1": "ISO_N", "3": "ISO_G", "2": "RGND"}, SOT23)
s.R("R20", "100k", "V_COIL", "ISO_G", R0603)

# ------------------------------------------------------------------------------------------------
s.block("7. RELAY COIL DRIVERS",
        "Q1 to Q3 drive the output relays on this board. Q4 to Q7 drive the relays off the board through J3: the grid pair\n"
        "nearer the grid (A), the grid pair nearer the bus (B), neutral-to-earth, and the start-up limiter bypass.\n"
        "Q8 holds the neutral-to-earth relay off whenever either grid pair is commanded on. J4 reads that relay's\n"
        "monitoring contact (closed to RGND = relay at rest).")
CMD = ["K1", "K2", "K3", "KGA", "KGB", "KNE", "KPRE"]
for i, k in enumerate(CMD):
    coil = f"{k}_C"
    s.R(f"R{1 + i}", "10k", f"{k}_ON", "RGND", R0603)
    s.R(f"R{11 + i}", "1k" if k == "KNE" else "100", f"{k}_ON", f"{k}_G", R0603)
    s.part("Transistor_FET", "AO3400A", f"Q{1 + i}", "AO3400A", {"1": f"{k}_G", "3": coil, "2": "RGND"}, SOT23)
    s.D(f"D{1 + i}", "SS14", "V_COIL", coil, SMA, sym="D_Schottky")
s.part("Connector_Generic", "Conn_01x06", "J3", "RELAY COILS OFF BOARD",
       {"1": "V_COIL", "2": "V_COIL", "3": "KGA_C", "4": "KGB_C", "5": "KNE_C", "6": "KPRE_C"}, XH6)
s.part("Diode", "BAT54C", "D8", "BAT54C", {"1": "KGA_ON", "2": "KGB_ON", "3": "LOCK"}, SOT23)
s.R("R18", "100k", "LOCK", "RGND", R0603); s.C("C32", "100n", "LOCK", "RGND", C0603)
s.part("Transistor_FET", "AO3400A", "Q8", "AO3400A", {"1": "LOCK", "3": "KNE_G", "2": "RGND"}, SOT23)
s.part("Connector_Generic", "Conn_01x02", "J4", "N-E RELAY MONITOR", {"1": "NE_MON", "2": "RGND"}, XH2)
s.R("R9", "10k", "+3V3", "NE_MON", R0603); s.C("C33", "100n", "NE_MON", "RGND", C0603)

OUT = os.path.join(HERE, "ac.kicad_sch")
if "--check" in sys.argv:
    sys.exit(0 if schlib.check(OUT) else 1)
s.write(OUT, "AC side: filter, outputs, measuring, relay drivers", "0.1",
        ["Main unit board 4 of 5. Live board: joined to the mains and the rail. Only J26 is earth.",
         "Off the board: filter inductors, damping resistor, grid relays, fuses, surge arresters."])
