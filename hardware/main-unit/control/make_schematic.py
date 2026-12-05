#!/usr/bin/env python3
"""Schematic of the control board: the two processors, their supplies, the hardware trip circuits on each side,
and the isolated links between the battery side, the rail side and the display.

Net names: ..._B is on the battery side (BGND), ..._S is on the display side (GND_S, safe to touch), everything
else is on the rail side (RGND, live).

Run:  python3 make_schematic.py      then      python3 make_schematic.py --check
"""
import collections, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "common"))
import schlib

R0603 = "Resistor_SMD:R_0603_1608Metric"; R1206 = "Resistor_SMD:R_1206_3216Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"; C0805 = "Capacitor_SMD:C_0805_2012Metric"; C1206 = "Capacitor_SMD:C_1206_3216Metric"
SMA = "Diode_SMD:D_SMA"; SOT23 = "Package_TO_SOT_SMD:SOT-23"; SOT23_5 = "Package_TO_SOT_SMD:SOT-23-5"
SOT23_6 = "Package_TO_SOT_SMD:SOT-23-6"; SOT223 = "Package_TO_SOT_SMD:SOT-223-3_TabPin2"
SOIC8 = "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm"; SOIC8W = "Package_SO:SOIC-8_7.5x5.85mm_P1.27mm"
SOIC14 = "Package_SO:SOIC-14_3.9x8.7mm_P1.27mm"; TSSOP16 = "Package_SO:TSSOP-16_4.4x5mm_P0.65mm"
LQFP64 = "Package_QFP:LQFP-64_10x10mm_P0.5mm"; XTAL = "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm"
IND = "Inductor_SMD:L_Taiyo-Yuden_NR-60xx"; LED0805 = "LED_SMD:LED_0805_2012Metric"
ELKO = "Capacitor_THT:CP_Radial_D8.0mm_P3.50mm"; BTN = "Button_Switch_SMD:SW_Push_1P1T_XKB_TS-1187A"
IDC = "Connector_IDC:IDC-Header_2x%02d_P2.54mm_Vertical"
XH = "Connector_JST:JST_XH_B%dB-XH-A_1x%02d_P2.50mm_Vertical"
VH2 = "Connector_JST:JST_VH_B2P-VH_1x02_P3.96mm_Vertical"; VH2B = "Connector_JST:JST_VH_B2P-VH-B_1x02_P3.96mm_Vertical"
VH3 = "Connector_JST:JST_VH_B3P-VH_1x03_P3.96mm_Vertical"
MICROFIT8 = "Connector_Molex:Molex_Micro-Fit_3.0_43045-0812_2x04_P3.00mm_Vertical"
HDR = "Connector_PinHeader_2.54mm:PinHeader_1x%02d_P2.54mm_Vertical"
CAPFP = {"10u": C0805, "22u": C0805, "4u7": C0805, "10u 25V": C1206}

s = schlib.Sch("control", "main-unit-control")
s.power = ["BGND", "RGND", "GND_S", "+5V_S", "+12V_B", "+5V_B", "+15V_R", "+5V_R", "+12V_R", "VDDA_B", "VDDA_R",
           "+12V_IN_B", "+15V_INA", "+15V_INB"]
SYMLIB = os.path.abspath(os.path.join(HERE, "..", "..", "common", "main-unit.kicad_sym"))
cnt = collections.Counter({"U": 59, "D": 59, "C": 99})      # numbered parts below these are named by hand


def ref(p):
    cnt[p] += 1
    return f"{p}{cnt[p]}"


def R(v, a, b, fp=R0603):
    r = ref("R"); s.R(r, v, a, b, fp); return r


def C(v, a, b):
    c = ref("C"); s.C(c, v, a, b, CAPFP.get(v, C0603)); return c


def fet(gate, drain, source, p=False):
    q = ref("Q"); name = "AO3401A" if p else "AO3400A"
    s.part("Transistor_FET", name, q, name, {"1": gate, "3": drain, "2": source}, SOT23); return q


def bat54s(low, high, mid):
    d = ref("D"); s.part("Diode", "BAT54S", d, "BAT54S", {"1": low, "2": high, "3": mid}, SOT23)


class Comparators:
    """Hands out the four halves of LM339 packages. Outputs are open collector: low when minus is above plus."""
    UNITS = (("5", "4", "2"), ("7", "6", "1"), ("11", "10", "13"), ("9", "8", "14"))

    def __init__(self, v5, v3, gnd):
        self.v5, self.v3, self.gnd, self.used = v5, v3, gnd, []

    def add(self, plus, minus, out):
        self.used.append((plus, minus, out))

    def flush(self):
        while self.used:
            four, self.used = self.used[:4], self.used[4:]
            four += [(self.gnd, self.v3, None)] * (4 - len(four))       # spare halves parked
            nets = {"3": self.v5, "12": self.gnd}
            for (p, m, o), (pp, pm, po) in zip(four, self.UNITS):
                nets[pp], nets[pm], nets[po] = p, m, o
            s.part("Comparator", "LM339", ref("U"), "LM339", nets, SOIC14)
            C("100n", self.v5, self.gnd)


def buck(vin, vout, gnd, top, bottom_series, bottom_parallel=()):
    """TPS54202 step-down: vout = 0.596 V x (1 + top / bottom)."""
    u = ref("U"); sw, fb, boot = f"SW_{u}", f"FB_{u}", f"BOOT_{u}"
    s.part("Regulator_Switching", "TPS54202DDC", u, "TPS54202", {"3": vin, "5": None, "1": gnd, "6": boot, "2": sw, "4": fb}, SOT23_6)
    C("100n", boot, sw); s.part("Device", "L", ref("L"), "10uH 3A", {"1": sw, "2": vout}, IND)
    R(top, vout, fb)
    node = fb
    for i, v in enumerate(bottom_series):
        nxt = gnd if i == len(bottom_series) - 1 and not bottom_parallel else f"{fb}_{i}"
        R(v, node, nxt); node = nxt
    for v in bottom_parallel:
        R(v, node, gnd)
    C("10u 25V", vin, gnd); C("10u 25V", vin, gnd); C("22u", vout, gnd); C("22u", vout, gnd)


def ldo(v5, v3, gnd):
    s.part("Regulator_Linear", "AMS1117-3.3", ref("U"), "AMS1117-3.3", {"3": v5, "1": gnd, "2": v3}, SOT223)
    C("10u", v5, gnd); C("22u", v3, gnd)


_, MCUPINS = schlib.load_symbol("MCU_ST_STM32G4", "STM32G474RETx")


def mcu(u, x, gnd, v3, pins, swd):
    """One STM32G474RET6 with crystal, decoupling, reset capacitor, debug header and a light."""
    vdda = f"VDDA{x}"
    full = {"VDD": v3, "VBAT": v3, "VSS": gnd, "VSSA": gnd, "VDDA": vdda, "VREF+": vdda,
            "PA13": f"SWDIO{x}", "PA14": f"SWCLK{x}", "PG10": f"NRST{x}", "PF0": f"OSC_IN{x}", "PF1": f"OSC_OUT{x}", "PB8": f"LED{x}"}
    full.update(pins)
    missing = sorted({p["name"] for p in MCUPINS} - set(full))
    assert not missing, missing
    s.part("MCU_ST_STM32G4", "STM32G474RETx", u, "STM32G474RET6", {p["number"]: full[p["name"]] for p in MCUPINS}, LQFP64)
    for _ in range(5):
        C("100n", v3, gnd)
    C("4u7", v3, gnd); R("10R", v3, vdda, R1206); C("1u", vdda, gnd); C("100n", vdda, gnd)
    s.part("Device", "Crystal_GND24", ref("Y"), "8 MHz", {"1": f"OSC_IN{x}", "3": f"OSC_OUT{x}", "2": gnd, "4": gnd}, XTAL)
    C("18p", f"OSC_IN{x}", gnd); C("18p", f"OSC_OUT{x}", gnd); C("100n", f"NRST{x}", gnd)
    s.part("Connector_Generic", "Conn_01x05", swd, "DEBUG", {"1": v3, "2": f"SWDIO{x}", "3": f"SWCLK{x}", "4": f"NRST{x}", "5": gnd}, HDR % 5)
    d = ref("D"); s.part("Device", "LED", d, "green", {"1": gnd, "2": f"LEDA{x}"}, LED0805); R("1k", f"LED{x}", f"LEDA{x}")
    R("10k", f"LED{x}", gnd)                      # this pin also selects the start-up mode: it must be low at reset


def safety(x, gnd, v3, cmp, trips, vref, alive, ok_in, inhibit=()):
    """Latch, alive detector and enable. trips: names of nodes that go high on a fault.
    Returns the enable node: about 2.7 V only while the processor toggles 'alive', the other side reports OK
    and no trip is latched."""
    ts, tn, hold, en = f"TRIP_SUM{x}", f"TRIP_N{x}", f"HOLD{x}", f"EN{x}"
    srcs = list(trips) + [f"HOLD_D{x}"]
    if len(srcs) % 2:
        srcs.append(None)
    for a, b in zip(srcs[::2], srcs[1::2]):
        nets = {"1": a, "3": ts}
        nets["2"] = b if b else gnd
        s.part("Diode", "BAT54C", ref("D"), "BAT54C", nets, SOT23)
    R("1M", ts, gnd); C("1n", ts, gnd)
    cmp.add(vref, ts, tn); R("10k", v3, tn)       # latch: TRIP_N goes low when the sum passes 1.65 V
    fet(tn, hold, v3, p=True); R("100k", hold, gnd); R("10k", hold, f"HOLD_D{x}")     # and holds itself there
    sw = ref("SW"); s.part("Switch", "SW_Push", sw, "CLEAR TRIP", {"1": f"CLR{x}", "2": gnd}, BTN); R("100", ts, f"CLR{x}")
    d = ref("D"); s.part("Device", "LED", d, "red", {"1": gnd, "2": f"TRIPLED{x}"}, LED0805); R("1k", hold, f"TRIPLED{x}")
    u = ref("U")
    s.part("74xGxx", "74LVC1G08", u, "74LVC1G08", {"1": alive, "2": ok_in, "4": f"PUMP_IN{x}", "5": v3, "3": gnd}, SOT23_5)
    C("100n", v3, gnd); R("100k", ok_in, gnd); R("100k", alive, gnd)
    C("100n", f"PUMP_IN{x}", f"PUMP{x}"); bat54s(gnd, en, f"PUMP{x}"); C("1u", en, gnd); R("100k", en, gnd)
    fet(hold, en, gnd)                            # a latched trip pulls the enable down
    for node in inhibit:
        fet(node, en, gnd)                        # these pull the enable down without latching
    # for about a second after power-up the latch is held clear, while the measuring circuits settle
    por = f"POR{x}"
    C("1u", v3, por); R("1M", por, gnd); bat54s(gnd, v3, por); fet(por, ts, gnd)
    return en, sw


def high_side(en, vin, outs, gnd):
    """P-channel switches from vin to each output, on while 'en' is high."""
    gp, gn = f"GP_{en}", f"GN_{en}"
    fet(en, gn, gnd); R("10k", vin, gp); R("10k", gp, gn)
    for o in outs:
        fet(gp, o, vin, p=True); C("100n", o, gnd)


def ntc(net, v3, gnd):
    R("10k", v3, net); C("100n", net, gnd)


# =================================================================================================
G, V3, V5 = "BGND", "+3V3_B", "+5V_B"
s.block("1. BATTERY SIDE: SUPPLY AND PROCESSOR",
        "J30 takes 12 V from the bought supply module that runs from the battery (through the 2 A fuse, ahead of the\n"
        "contactor). A reversed battery gives no supply, so the contactor cannot close onto it.\n"
        "U1 times the three battery stages (two timer outputs per bridge half), reads their currents and temperatures,\n"
        "runs the contactor, the pre-charge relay and the fans, and talks to the four battery modules.")
s.part("Connector_Generic", "Conn_01x02", "J30", "12V IN (BATTERY SIDE)", {"1": "+12V_IN_B", "2": G}, VH2)
s.D("D30", "SS34", "+12V_B", "+12V_IN_B", SMA, sym="D_Schottky")
s.CP("C30", "220u 25V", "+12V_B", G, ELKO)
buck("+12V_B", V5, G, "15k", ["1k", "1k"]); ldo(V5, V3, G)
PB = {"PA0": "S1_I_B", "PA1": "S2_I_B", "PA2": "S3_I_B", "PA3": "S1_NTC_HS_B", "PA4": "S1_NTC_TX_B", "PA5": "S2_NTC_HS_B",
      "PA6": "S2_NTC_TX_B", "PA7": "S3_NTC_HS_B", "PC4": "S3_NTC_TX_B", "PC0": "V_PACK_B", "PC1": "V_STG_B", "PC2": "I_BAT_B",
      "PC3": "CHG_V_B", "PC5": "DSG_V_B", "PB0": "V12_MON_B", "PB1": "NTC_AIR_B", "PB2": "IREF_MON_B", "PB11": "FAN_TACH2_B",
      "PA8": "S1_LV_X_B", "PA9": "S1_LV_XB_B", "PA10": "S1_HV_Y_B", "PA11": "S1_HV_YB_B", "PB12": "S2_LV_X_B", "PB13": "S2_LV_XB_B",
      "PB14": "S2_HV_Y_B", "PB15": "S2_HV_YB_B", "PC8": "S3_LV_X_B", "PC9": "S3_LV_XB_B", "PC6": "S3_HV_Y_B", "PC7": "S3_HV_YB_B",
      "PB3": "S1_EN_N_B", "PB4": "S2_EN_N_B", "PB7": "S3_EN_N_B", "PB9": "CONT_ON_B", "PC14": "PRE_ON_B", "PC13": "ALIVE_B",
      "PC15": "BUS5_ON_B", "PB10": "TRIP_N_B", "PC12": "CHG_OK_B", "PD2": "DSG_OK_B", "PA15": "FAN_PWM_B", "PA12": "FAN_TACH1_B",
      "PC10": "UTX_B", "PC11": "URX_B", "PB5": "CAN_RX_B", "PB6": "CAN_TX_B"}
mcu("U1", "_B", G, V3, PB, "J39")
R("100k", "+12V_B", "V12_MON_B"); R("15k", "V12_MON_B", G); C("100n", "V12_MON_B", G)

s.block("2. BATTERY SIDE: STAGES, FANS",
        "J11 to J13: one 16-way ribbon to each battery stage board. +12V_GD is the gate-drive supply of the stages: it is\n"
        "present only while the enable of block 4 is up. J33 and J34 are 4-wire fans; J35 is the inlet air sensor.")
for n in (1, 2, 3):
    p = f"S{n}_"
    s.part("Connector_Generic", "Conn_02x08_Odd_Even", f"J1{n}", f"STAGE {n}",
           {"1": "+12V_GD_B", "2": "+12V_GD_B", "3": G, "4": G, "5": p + "LV_X_B", "6": G, "7": p + "LV_XB_B", "8": G,
            "9": p + "HV_Y_B", "10": G, "11": p + "HV_YB_B", "12": p + "EN_N_B", "13": V3, "14": p + "I_B",
            "15": p + "NTC_HS_B", "16": p + "NTC_TX_B"}, IDC % 8)
    ntc(p + "NTC_HS_B", V3, G); ntc(p + "NTC_TX_B", V3, G); R("10k", V3, p + "EN_N_B"); C("1n", p + "I_B", G)
    for sig in ("LV_X_B", "LV_XB_B", "HV_Y_B", "HV_YB_B"):
        R("10k", p + sig, G)
for j, tach in (("J33", "FAN_TACH1_B"), ("J34", "FAN_TACH2_B")):
    s.part("Connector_Generic", "Conn_01x04", j, "FAN", {"1": G, "2": "+12V_B", "3": tach, "4": "FAN_PWM_B"}, HDR % 4)
    R("10k", V3, tach)
s.part("Connector_Generic", "Conn_01x02", "J35", "NTC INLET AIR", {"1": "NTC_AIR_B", "2": G}, XH % (2, 2)); ntc("NTC_AIR_B", V3, G)

s.block("3. BATTERY SIDE: MODULE CABLE, PACK CURRENT AND VOLTAGE",
        "J20 is the 8-wire cable to the battery modules: 5 V, CAN and the two permit loops. Each loop is fed through 1 k and\n"
        "ends in the 1 k of the end plug, so a healthy loop sits at half of 5 V. U20 measures the pack shunt (100 micro-ohm,\n"
        "off the board, in the negative lead): 1.65 V at zero, 5 mV per amp, positive = charging.\n"
        "J22 brings the battery positive from both sides of the contactor through thin fused leads: 130 V gives 2.5 V.")
s.part("Connector_Generic", "Conn_01x08", "J20", "BATTERY MODULES",
       {"1": "+5V_BUS_B", "2": G, "3": "CANH_B", "4": "CANL_B", "5": "CHG_LOOP_B", "6": "DSG_LOOP_B", "7": G, "8": None}, MICROFIT8)
fet("BUS5_ON_B", "BUS5_G_B", G); R("10k", "BUS5_ON_B", G); R("10k", V5, "BUS5_G_B"); fet("BUS5_G_B", "BUS5_SW_B", V5, p=True)
s.part("Device", "Polyfuse", "F20", "0.5A resettable", {"1": "BUS5_SW_B", "2": "+5V_BUS_B"}, "Fuse:Fuse_1812_4532Metric")
C("10u", "+5V_BUS_B", G); s.part("Device", "D_TVS", "D20", "SMAJ5.0A", {"1": "+5V_BUS_B", "2": G}, SMA)
s.part("Interface_CAN_LIN", "SN65HVD230", "U21", "SN65HVD230",
       {"1": "CAN_TX_B", "4": "CAN_RX_B", "5": None, "8": "CAN_RS_B", "3": V3, "2": G, "7": "CANH_B", "6": "CANL_B"}, SOIC8)
R("10k", "CAN_RS_B", G); C("100n", V3, G); R("120", "CANH_B", "CANL_B")
s.part("Device", "D_TVS_Dual_AAC", "D21", "PESD2CAN", {"1": "CANH_B", "2": "CANL_B", "3": G}, SOT23)
cb = Comparators(V5, V3, G)
R("15k", V5, "LOOP_HI_B"); R("4k7", "LOOP_HI_B", "LOOP_LO_B"); R("6k8", "LOOP_LO_B", G)
for loop in ("CHG", "DSG"):
    R("1k", V5, f"{loop}_LOOP_B"); R("4k7", f"{loop}_LOOP_B", f"{loop}_V_B"); R("10k", f"{loop}_V_B", G); C("100n", f"{loop}_V_B", G)
    cb.add("LOOP_HI_B", f"{loop}_V_B", f"{loop}_OK_B"); cb.add(f"{loop}_V_B", "LOOP_LO_B", f"{loop}_OK_B")
    R("10k", V3, f"{loop}_OK_B")
s.part("Connector_Generic", "Conn_01x02", "J21", "PACK SHUNT SENSE", {"1": "SHP_B", "2": "SHN_B"}, XH % (2, 2))
s.part("Amplifier_Current", "INA181", "U20", "INA181A2", {"3": "SHP_B", "4": "SHN_B", "6": V3, "2": G, "5": "IREF_B", "1": "IBAT_RAW_B"}, SOT23_6)
C("100n", V3, G); R("100", "IBAT_RAW_B", "I_BAT_B"); C("100n", "I_BAT_B", G); R("100k", "SHN_B", G)
R("10k", V3, "DIR_HI_B"); R("100", "DIR_HI_B", "DIR_H1_B"); R("100", "DIR_H1_B", "IREF_IN_B")
R("100", "IREF_IN_B", "DIR_L1_B"); R("100", "DIR_L1_B", "DIR_LO_B"); R("10k", "DIR_LO_B", G); C("100n", "IREF_IN_B", G)
s.part("Amplifier_Operational", "MCP6002-xSN", "U22", "MCP6002",
       {"3": "IREF_IN_B", "2": "IREF_B", "1": "IREF_B", "5": "IREF_IN_B", "6": "IREF_MON_B", "7": "IREF_MON_B", "8": V3, "4": G}, SOIC8)
C("100n", V3, G)
s.part("Connector_Generic", "Conn_01x03", "J22", "BATTERY + SENSE", {"1": "VPK_IN_B", "2": None, "3": "VSG_IN_B"}, VH3)
for tag, out in (("VPK", "V_PACK_B"), ("VSG", "V_STG_B")):
    nodes = [f"{tag}_IN_B"] + [f"{tag}{i}_B" for i in range(1, 6)] + [out]
    for i in range(6):
        R("100k" if i < 5 else "10k", nodes[i], nodes[i + 1])
    R("10k", out, G); C("100n", out, G); bat54s(G, V3, out)

s.block("4. BATTERY SIDE: HARDWARE TRIPS AND CONTACTOR",
        "No software in this block. A trip is latched (red light) until SW1 is pressed. Trips: pack above about 130 V;\n"
        "pack current beyond +-255 A; a permit loop open while current still flows the forbidden way for about a second.\n"
        "Not latched: with both permit loops open (as while the modules are still waking) the enable simply stays down.\n"
        "The enable also needs the processor's alive signal toggling and the rail side reporting OK. The enable feeds the stages' gate supply and the coil supply. The coil supply passes through the pilot\n"
        "contact of the battery plug (J32), so pulling the plug drops the contactor (J31) and the pre-charge relay (J36).")
R("1k", V3, "OC_HI_B"); R("6k8", "OC_HI_B", "OC_LO_B"); R("1k", "OC_LO_B", G)
R("4k7", V3, "OV_REF_B"); R("15k", "OV_REF_B", G)
TR = []
for name, plus, minus, pull, cap in (("X_OV_B", "V_PACK_B", "OV_REF_B", "10k", "100n"), ("X_OC1_B", "I_BAT_B", "OC_HI_B", "10k", "1n"),
                                     ("X_OC2_B", "OC_LO_B", "I_BAT_B", "10k", "1n"), ("X_CHG_B", "I_BAT_B", "DIR_HI_B", "100k", "10u"),
                                     ("X_DSG_B", "DIR_LO_B", "I_BAT_B", "100k", "10u")):
    cb.add(plus, minus, name); R(pull, V3, name); C(cap, name, G); TR.append(name)
fet("CHG_OK_B", "X_CHG_B", G); fet("DSG_OK_B", "X_DSG_B", G)          # a permitted direction never trips
R("100k", V3, "X_BOTH_B"); C("1u", "X_BOTH_B", G); fet("CHG_OK_B", "X_BOTH_B", G); fet("DSG_OK_B", "X_BOTH_B", G)
EN_B, _ = safety("_B", G, V3, cb, TR, "IREF_B", "ALIVE_B", "OK_R_B", inhibit=["X_BOTH_B"])
cb.flush()
high_side(EN_B, "+12V_B", ["+12V_GD_B", "+12V_SAFE_B"], G)
s.part("Connector_Generic", "Conn_01x02", "J32", "PLUG PILOT CONTACT", {"1": "+12V_SAFE_B", "2": "COIL_P_B"}, XH % (2, 2))
s.part("Connector_Generic", "Conn_01x02", "J31", "CONTACTOR COIL", {"1": "COIL_P_B", "2": "CONT_C_B"}, VH2)
s.part("Connector_Generic", "Conn_01x02", "J36", "PRE-CHARGE RELAY COIL", {"1": "COIL_P_B", "2": "PRE_C_B"}, XH % (2, 2))
for cmd, coil, d in (("CONT_ON_B", "CONT_C_B", "D31"), ("PRE_ON_B", "PRE_C_B", "D32")):
    R("10k", cmd, G); R("100", cmd, cmd.replace("_ON_", "_G_")); fet(cmd.replace("_ON_", "_G_"), coil, G)
    s.D(d, "SS34", "COIL_P_B", coil, SMA, sym="D_Schottky")

# =================================================================================================
G, V3, V5 = "RGND", "+3V3_R", "+5V_R"
s.block("5. RAIL SIDE: SUPPLY AND PROCESSOR",
        "Everything in blocks 5 to 7 is live (joined to the rail and the mains). J40 takes 15 V from the supply module fed\n"
        "by the battery, J41 from the start-up module fed by the rail or grid; the higher one wins.\n"
        "U2 runs the two solar stages, the output bridge and the relays, and reads the rail-side measurements.\n"
        "U43 lets one input read the slow signals: four temperatures, earth voltage, 15 V, and two status lines.")
s.part("Connector_Generic", "Conn_01x02", "J40", "15V IN A (FROM BATTERY)", {"1": "+15V_INA", "2": G}, VH2)
s.part("Connector_Generic", "Conn_01x02", "J41", "15V IN B (FROM RAIL OR GRID)", {"1": "+15V_INB", "2": G}, VH2)
s.D("D40", "SS34", "+15V_R", "+15V_INA", SMA, sym="D_Schottky"); s.D("D41", "SS34", "+15V_R", "+15V_INB", SMA, sym="D_Schottky")
s.CP("C40", "220u 25V", "+15V_R", G, ELKO)
buck("+15V_R", V5, G, "15k", ["1k", "1k"]); ldo(V5, V3, G)
buck("+15V_R", "+12V_R", G, "100k", ["4k7"], ["1k", "1k"])
PR = {"PA0": "ISH_P", "PA1": "ISH_N", "PA2": "V_BUS", "PA3": "V_MIDAC", "PA4": "V_GRID", "PA5": "VREF", "PA6": "I_BR", "PA7": "I_GRID",
      "PC0": "I_O1", "PC1": "I_O2", "PC2": "I_O3", "PC3": "I_PV1", "PC4": "I_PV2", "PC5": "V_PV1", "PB0": "V_PV2", "PB1": "V_RAIL",
      "PB2": "V_MID", "PB11": "LEAK", "PB15": "MUX_OUT", "PA8": "PWM_S1", "PA9": "PWM_S2", "PA10": "PWM_S3", "PA11": "PWM_S4",
      "PB12": "PWM_S5", "PB13": "PWM_S6", "PB14": "PWM_PV1", "PC8": "PWM_PV2", "PA12": "K1_ON", "PB7": "K2_ON", "PB9": "K3_ON",
      "PB10": "KGA_ON", "PC6": "KGB_ON", "PC7": "KNE_ON", "PC9": "KPRE_ON", "PC13": "ISO_TEST", "PC14": "BLEED_ON", "PC15": "DRV_EN",
      "PA15": "MUX_S0", "PB4": "MUX_S1", "PB3": "MUX_S2", "PC12": "ALIVE_R", "PD2": "TRIP_N_R", "PC10": "UTX_R", "PC11": "URX_R",
      "PB5": "DCAN_RX", "PB6": "DCAN_TX"}
# PA15, PB4 and PB3 are pulled up during reset, so they carry only the selector lines, never a relay command
mcu("U2", "_R", G, V3, PR, "J49")
s.part("74xx", "74HC4051", "U43", "74HC4051",
       {"3": "MUX_OUT", "11": "MUX_S0", "10": "MUX_S1", "9": "MUX_S2", "6": G, "16": V3, "8": G, "7": G, "13": "NTC_RAIL", "14": "NTC_BR",
        "15": "NTC_L1", "12": "NTC_L2", "1": "V_PE", "5": "V15_MON", "2": "SH_DIAG", "4": "NE_MON"}, TSSOP16)
C("100n", V3, G); R("100k", "+15V_R", "V15_MON"); R("15k", "V15_MON", G); C("100n", "V15_MON", G); C("1n", "MUX_OUT", G)
for n in ("NTC_RAIL", "NTC_BR", "NTC_L1", "NTC_L2"):
    ntc(n, V3, G)

s.block("6. RAIL SIDE: CONNECTIONS TO THE OTHER BOARDS",
        "J50 rail and solar board, J51 output bridge board, J52 AC board. +15V_GD is their gate-drive supply and exists only\n"
        "while the enable of block 7 is up. J53 to J55 carry it to the rail-side drivers of the three battery stages.\n"
        "J42 is the 12 V relay supply to the AC board: it needs only the alive signal, so a trip does not drop the grid.\n"
        "J56 is the earth-leakage sensor (5 V supply; its output is halved for the processor).")
s.part("Connector_Generic", "Conn_02x10_Odd_Even", "J50", "RAIL AND SOLAR BOARD",
       {"1": "+15V_GD", "2": "+15V_GD", "3": G, "4": G, "5": "PWM_PV1", "6": G, "7": "PWM_PV2", "8": G, "9": "BLEED_ON", "10": "DRV_EN",
        "11": "I_PV1", "12": "I_PV2", "13": "V_PV1", "14": "V_PV2", "15": "V_RAIL", "16": "V_MID", "17": V3, "18": "NTC_RAIL",
        "19": G, "20": G}, IDC % 10)
s.part("Connector_Generic", "Conn_02x08_Odd_Even", "J51", "OUTPUT BRIDGE BOARD",
       {"1": "+15V_GD", "2": "+15V_GD", "3": G, "4": G, "5": "PWM_S1", "6": "PWM_S2", "7": "PWM_S3", "8": "PWM_S4", "9": "PWM_S5",
        "10": "PWM_S6", "11": "BR_EN_N", "12": G, "13": V3, "14": "I_BR", "15": "NTC_BR", "16": G}, IDC % 8)
s.part("Connector_Generic", "Conn_02x17_Odd_Even", "J52", "AC BOARD",
       {"1": V3, "2": V3, "3": G, "4": G, "5": "K1_ON", "6": "K2_ON", "7": "K3_ON", "8": "KGA_ON", "9": "KGB_ON", "10": "KNE_ON",
        "11": "KPRE_ON", "12": "ISO_TEST", "13": "NE_MON", "14": "SH_DIAG", "15": G, "16": G, "17": "I_O1", "18": G, "19": "I_O2",
        "20": G, "21": "I_O3", "22": G, "23": "I_GRID", "24": G, "25": "ISH_P", "26": "ISH_N", "27": "V_BUS", "28": "VREF",
        "29": "V_MIDAC", "30": G, "31": "V_GRID", "32": "V_PE", "33": "NTC_L1", "34": "NTC_L2"}, IDC % 17)
for sig in ("PWM_S1", "PWM_S2", "PWM_S3", "PWM_S4", "PWM_S5", "PWM_S6", "PWM_PV1", "PWM_PV2", "DRV_EN", "BLEED_ON",
            "K1_ON", "K2_ON", "K3_ON", "KGA_ON", "KGB_ON", "KNE_ON", "KPRE_ON", "ISO_TEST"):
    R("10k", sig, G)
fet("DRV_EN", "BR_EN_N", G); R("10k", V3, "BR_EN_N")                    # the bridge's enable is active low
for sig in ("ISH_P", "ISH_N", "I_BR", "I_PV1", "I_PV2", "V_RAIL", "V_BUS"):
    C("1n", sig, G)
for n in (1, 2, 3):
    s.part("Connector_Generic", "Conn_01x02", f"J5{2 + n}", f"STAGE {n} GATE SUPPLY", {"1": "+15V_GD", "2": G}, VH2B)
s.part("Connector_Generic", "Conn_01x02", "J42", "RELAY SUPPLY 12V", {"1": "V_COIL", "2": G}, VH2)
s.part("Connector_Generic", "Conn_01x04", "J56", "EARTH-LEAKAGE SENSOR", {"1": V5, "2": G, "3": "LEAK_RAW", "4": None}, XH % (4, 4))
R("10k", "LEAK_RAW", "LEAK"); R("10k", "LEAK", G); C("100n", "LEAK", G)

s.block("7. RAIL SIDE: HARDWARE TRIPS",
        "No software in this block. Trips, latched until SW2 is pressed: rail above about 525 V; bridge current beyond\n"
        "+-97 A; either solar string above 29 A; AC bus beyond +-427 V; more than about 5 A of DC in the output\n"
        "(U44 averages the shunt signal over a second and multiplies it by ten).\n"
        "The enable needs the alive signal toggling, no trip, and the battery side reporting OK.")
cr = Comparators(V5, V3, G)
R("1k", V3, "OC_HI"); R("6k8", "OC_HI", "OC_LO"); R("1k", "OC_LO", G)
R("4k7", V3, "ACV_HI"); R("15k", "ACV_HI", "ACV_LO"); R("4k7", "ACV_LO", G)
R("4k7", V3, "RAILOV_REF"); R("100k", "RAILOV_REF", G)
R("15k", V3, "DC_HI"); R("10k", "DC_HI", "DC_LO"); R("15k", "DC_LO", G)
s.part("Amplifier_Operational", "MCP6002-xSN", "U44", "MCP6002",
       {"3": "DC_P", "2": "DC_M", "1": "DC_MON", "5": "VREF", "6": "VREF_BUF", "7": "VREF_BUF", "8": V3, "4": G}, SOIC8)
C("100n", V3, G)
R("10k", "ISH_P", "DC_P"); R("100k", "DC_P", "VREF_BUF"); C("10u", "DC_P", "VREF_BUF")
R("10k", "ISH_N", "DC_M"); R("100k", "DC_M", "DC_MON"); C("10u", "DC_M", "DC_MON")
TR = []
for name, plus, minus, cap in (("X_ROV", "V_RAIL", "RAILOV_REF", "100n"), ("X_BR1", "I_BR", "OC_HI", "1n"), ("X_BR2", "OC_LO", "I_BR", "1n"),
                               ("X_PV1", "I_PV1", "OC_HI", "1n"), ("X_PV2", "I_PV2", "OC_HI", "1n"), ("X_AC1", "V_BUS", "ACV_HI", "100n"),
                               ("X_AC2", "ACV_LO", "V_BUS", "100n"), ("X_DC1", "DC_MON", "DC_HI", "100n"), ("X_DC2", "DC_LO", "DC_MON", "100n")):
    cr.add(plus, minus, name); R("10k", V3, name); C(cap, name, G); TR.append(name)
EN_R, _ = safety("_R", G, V3, cr, TR, "VREF_BUF", "ALIVE_R", "OK_B_R")
cr.flush()
high_side(EN_R, "+15V_R", ["+15V_GD"], G)
C("100n", "ALIVE_R", "PUMP2_R"); bat54s(G, "EN_COIL", "PUMP2_R"); C("1u", "EN_COIL", G); R("100k", "EN_COIL", G)
high_side("EN_COIL", "+12V_R", ["V_COIL"], G)

# =================================================================================================
s.block("8. LINKS ACROSS THE ISOLATION BARRIERS",
        "U50 carries the serial link between the two processors. U51 carries one line each way: 'this side is not tripped'.\n"
        "Both are the type whose output goes low when the other side has no supply, so a dead side reads as not OK.\n"
        "U52 is the CAN link to the display. Its right-hand side and J60 are the only parts of the unit a user can touch;\n"
        "they are powered by the display's own 5 V.")
s.part("Isolator", "ISO7721DWV", "U50", "ISO7721FDWV",
       {"1": "+3V3_B", "2": "URX_B", "3": "UTX_B", "4": "BGND", "8": "+3V3_R", "7": "UTX_R", "6": "URX_R", "5": "RGND"}, SOIC8W)
s.part("Isolator", "ISO7721DWV", "U51", "ISO7721FDWV",
       {"1": "+3V3_B", "2": "OK_R_B", "3": "TRIP_N_B", "4": "BGND", "8": "+3V3_R", "7": "TRIP_N_R", "6": "OK_B_R", "5": "RGND"}, SOIC8W)
for _ in range(2):
    C("100n", "+3V3_B", "BGND"); C("100n", "+3V3_R", "RGND")
s.part(SYMLIB, "ISO1042", "U52", "ISO1042DWV",
       {"1": "+3V3_R", "2": "DCAN_TX", "3": "DCAN_RX", "4": "RGND", "8": "+5V_S", "7": "CANH_S", "6": "CANL_S", "5": "GND_S"}, SOIC8W)
C("100n", "+3V3_R", "RGND"); C("100n", "+5V_S", "GND_S"); C("10u", "+5V_S", "GND_S"); R("120", "CANH_S", "CANL_S")
s.part("Device", "D_TVS_Dual_AAC", "D52", "PESD2CAN", {"1": "CANH_S", "2": "CANL_S", "3": "GND_S"}, SOT23)
s.part("Connector_Generic", "Conn_01x04", "J60", "DISPLAY", {"1": "+5V_S", "2": "CANH_S", "3": "CANL_S", "4": "GND_S"}, XH % (4, 4))

OUT = os.path.join(HERE, "control.kicad_sch")
if "--check" in sys.argv:
    sys.exit(0 if schlib.check(OUT) else 1)
s.write(OUT, "Control: two processors, hardware trips, isolated links", "0.1",
        ["Main unit board 5 of 5. Three zones: battery side (left), rail side (live, right), display link (safe to touch).",
         "Supply modules, contactor, shunt and earth-leakage sensor are off the board."])
