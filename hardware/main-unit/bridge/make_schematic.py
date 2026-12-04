#!/usr/bin/env python3
"""Schematic of the output bridge board: the 12 kVA bridge with two freewheel switches (HERIC arrangement).

Run:  python3 make_schematic.py      then      python3 make_schematic.py --check
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "common"))
import schlib

R0603 = "Resistor_SMD:R_0603_1608Metric"; R1206 = "Resistor_SMD:R_1206_3216Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"; C0805 = "Capacitor_SMD:C_0805_2012Metric"
C1206 = "Capacitor_SMD:C_1206_3216Metric"; C1812 = "Capacitor_SMD:C_1812_4532Metric"
SMA = "Diode_SMD:D_SMA"
TO247 = "main-unit:TO-247-3_Vertical_Edge"
M5 = "MountingHole:MountingHole_5.3mm_M5_Pad_Via"
FILM = "Capacitor_THT:C_Rect_L31.5mm_W20.0mm_P27.50mm_MKS4"
MGJ = "Converter_DCDC:Converter_DCDC_Murata_MGJ2DxxxxxxSC_THT"

s = schlib.Sch("bridge", "main-unit-bridge")
s.power = ["RAIL+", "+15V_R", "+3V3", "A_OUT"]      # the supply modules drive the other power nets

# ------------------------------------------------------------------------------------------------
s.block("1. CONNECTION TO THE CONTROL BOARD",
        "Everything on this board is on the rail side: up to 520 V and not isolated from the mains. Treat it all as live.\n"
        "J1 goes to the rail side of the control board by a 16-way ribbon no longer than 200 mm.\n"
        "S1 to S6 are the six drive signals, high = on. EN_N must be pulled low to enable: with the ribbon unplugged\n"
        "R13 holds all three drivers off. I_BR is the bridge current: 13.2 mV per amp around 1.65 V.")
s.part("Connector_Generic", "Conn_02x08_Odd_Even", "J1", "TO CONTROL",
       {"1": "+15V_R", "2": "+15V_R", "3": "RGND", "4": "RGND", "5": "PWM_S1", "6": "PWM_S2", "7": "PWM_S3", "8": "PWM_S4",
        "9": "PWM_S5", "10": "PWM_S6", "11": "EN_N", "12": "RGND", "13": "+3V3", "14": "I_BR", "15": "NTC_HS", "16": "RGND"},
       "Connector_IDC:IDC-Header_2x08_P2.54mm_Vertical")
s.part("Connector_Generic", "Conn_01x02", "J2", "NTC HEATSINK", {"1": "NTC_HS", "2": "RGND"},
       "Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical")
for i in range(6):
    s.R(f"R{1 + i}", "10k", f"PWM_S{i + 1}", "RGND", R0603)
    s.R(f"R{7 + i}", "100", f"PWM_S{i + 1}", f"IN_S{i + 1}", R0603)
    s.C(f"C{1 + i}", "100p", f"IN_S{i + 1}", "RGND", C0603)
s.R("R13", "10k", "+3V3", "EN_N", R0603); s.C("C7", "100p", "EN_N", "RGND", C0603)
s.C("C8", "10u 25V", "+15V_R", "RGND", C1206); s.C("C9", "1u 25V", "+3V3", "RGND", C0805)

# ------------------------------------------------------------------------------------------------
s.block("2. GATE SUPPLIES AND DRIVERS",
        "PS1 to PS4: isolated 2 W supplies made for gate drives, 15 V in, +15 V and -5 V out (Murata MGJ2D151505SC).\n"
        "PS1 floats on bridge output A, PS2 on output B, PS3 on the freewheel node, PS4 serves the four low-side positions.\n"
        "U1: leg A (S1 high, S2 low). U2: leg B (S3 high, S4 low). R14 R15 set a minimum dead time of about 1 microsecond.\n"
        "U3: the two freewheel switches. Its dead-time pin is tied high, because both may be on together.")
drv = (("U1", "IN_S1", "IN_S2", "DT_A", "VPA", "OUT_HA", "VNA", "VPL", "OUT_LA", "VNL"),
       ("U2", "IN_S3", "IN_S4", "DT_B", "VPB", "OUT_HB", "VNB", "VPL", "OUT_LB", "VNL"),
       ("U3", "IN_S5", "IN_S6", "+3V3", "VPF", "OUT_F5", "VNF", "VPF", "OUT_F6", "VNF"))
c = 10
for u, ina, inb, dt, vda, oa, vsa, vdb, ob, vsb in drv:
    s.part("Driver_FET", "UCC21520DW", u, "UCC21520DW",
           {"1": ina, "2": inb, "3": "+3V3", "4": "RGND", "5": "EN_N", "6": dt, "7": None, "8": "+3V3",
            "9": vsb, "10": ob, "11": vdb, "12": None, "13": None, "14": vsa, "15": oa, "16": vda}, "main-unit:SOIC-16W_HV_8mm")
    s.C(f"C{c}", "100n", "+3V3", "RGND", C0603)
    s.C(f"C{c + 1}", "10u 25V", vda, vsa, C1206); s.C(f"C{c + 2}", "100n", vda, vsa, C0603)
    if u != "U3":
        s.C(f"C{c + 3}", "10u 25V", vdb, vsb, C1206); s.C(f"C{c + 4}", "100n", vdb, vsb, C0603)
    c += 5
s.R("R14", "100k", "DT_A", "RGND", R0603); s.C("C25", "2n2", "DT_A", "RGND", C0603)
s.R("R15", "100k", "DT_B", "RGND", R0603); s.C("C26", "2n2", "DT_B", "RGND", C0603)
for n, (vp, zero, vn) in enumerate((("VPA", "A", "VNA"), ("VPB", "B", "VNB"), ("VPF", "FW", "VNF"), ("VPL", "RGND", "VNL")), 1):
    s.part("Converter_DCDC", "MGJ2D151505SC", f"PS{n}", "MGJ2D151505SC",
           {"1": "+15V_R", "2": "RGND", "7": vp, "6": zero, "5": vn}, MGJ)
    s.C(f"C{26 + 3 * n - 2}", "10u 25V", "+15V_R", "RGND", C1206)
    s.C(f"C{26 + 3 * n - 1}", "10u 25V", vp, zero, C1206); s.C(f"C{26 + 3 * n}", "10u 25V", zero, vn, C1206)

# ------------------------------------------------------------------------------------------------
s.block("3. BRIDGE  (live)",
        "Ten 650 V 75 A IGBTs with fast diodes. Q1 Q2: S1, rail + to output A. Q3 Q4: S2, output A to rail -.\n"
        "Q5 Q6: S3, rail + to output B. Q7 Q8: S4, output B to rail -. Q9 (S5) and Q10 (S6): the freewheel pair,\n"
        "back to back between A and B with their emitters joined.\n"
        "Each gate has its own 6.8 ohm resistor, a 10 k resistor to the emitter and an 18 V two-way clamp.")
igbt = ((1, "OUT_HA", "RAIL+", "A"), (2, "OUT_HA", "RAIL+", "A"), (3, "OUT_LA", "A", "RGND"), (4, "OUT_LA", "A", "RGND"),
        (5, "OUT_HB", "RAIL+", "B"), (6, "OUT_HB", "RAIL+", "B"), (7, "OUT_LB", "B", "RGND"), (8, "OUT_LB", "B", "RGND"),
        (9, "OUT_F5", "A", "FW"), (10, "OUT_F6", "B", "FW"))
for q, out, col, emi in igbt:
    s.part("Transistor_FET", "IRFP4668PbF", f"Q{q}", "650V 75A IGBT", {"1": f"G{q}", "2": col, "3": emi}, TO247)
    s.R(f"R{20 + q}", "6R8", out, f"G{q}", R1206)
    s.R(f"R{30 + q}", "10k", f"G{q}", emi, R0603)
    s.part("Device", "D_TVS", f"D{q}", "SMAJ18CA", {"1": f"G{q}", "2": emi}, SMA)

# ------------------------------------------------------------------------------------------------
s.block("4. RAIL CAPACITORS, CURRENT SENSOR AND POWER CONNECTIONS  (live)",
        "C40 to C43: 10 uF 630 V film next to the bridge. C44 to C47: close decoupling. The large rail capacitors are on the\n"
        "rail board: bolt it beside this one and keep the two rail links short and wide.\n"
        "U5 reads the current of output A, including DC. J7 goes to the filter inductor in the live line, J8 to the one\n"
        "in the neutral line. J3 to J8 are bolted lugs (M5); each must carry 60 A.")
for i in range(4):
    s.C(f"C{40 + i}", "10u 630V film", "RAIL+", "RGND", FILM)
    s.C(f"C{44 + i}", "100n 1kV", "RAIL+", "RGND", C1812)
s.part("Sensor_Current", "ACS758xCB-100B-PFF", "U5", "ACS758LCB-100B",
       {"4": "A", "5": "A_OUT", "1": "+3V3", "2": "RGND", "3": "I_RAW"}, "Sensor_Current:Allegro_CB_PFF")
s.C("C48", "100n", "+3V3", "RGND", C0603)
s.R("R16", "100", "I_RAW", "I_BR", R0603); s.C("C49", "1n", "I_BR", "RGND", C0603)
for ref, label, net in (("J3", "RAIL+", "RAIL+"), ("J4", "RAIL+", "RAIL+"), ("J5", "RAIL-", "RGND"), ("J6", "RAIL-", "RGND"),
                        ("J7", "OUTPUT A TO INDUCTOR", "A_OUT"), ("J8", "OUTPUT B TO INDUCTOR", "B")):
    s.part("Connector_Generic", "Conn_01x01", ref, label, {"1": net}, M5)

OUT = os.path.join(HERE, "bridge.kicad_sch")
if "--check" in sys.argv:
    sys.exit(0 if schlib.check(OUT) else 1)
s.write(OUT, "Output bridge, 12 kVA", "0.1",
        ("Generated by make_schematic.py. Not built or tested. Connections are shown by net names.",
         "All of this board is on the rail side: up to 520 V and not isolated from the mains."))
