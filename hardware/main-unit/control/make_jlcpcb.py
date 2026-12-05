#!/usr/bin/env python3
"""Ordering files for the control board. Run after make_pcb.py:  python3 make_jlcpcb.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "common"))
import jlcpcb

HAND = {
    **{f"J{i}": "2 x 8 pin shrouded box header, 2.54 mm (ribbon to a battery stage board)" for i in (11, 12, 13)},
    "J20": "Molex Micro-Fit 3.0 43045-0812, 2 x 4, vertical (harness to the battery modules)",
    "J21": "JST B2B-XH-A (LCSC C158012), sense leads of the pack current shunt",
    "J22": "JST B3P-VH, battery positive sense from both sides of the contactor (fused leads)",
    "J30": "JST B2P-VH, 12 V from the battery-side supply module",
    "J31": "JST B2P-VH, coil of the battery contactor",
    "J32": "JST B2B-XH-A (LCSC C158012), pilot contact of the battery plug",
    "J33": "1 x 4 pin header, 2.54 mm, fan 1", "J34": "1 x 4 pin header, 2.54 mm, fan 2",
    "J35": "JST B2B-XH-A (LCSC C158012), inlet air temperature sensor",
    "J36": "JST B2B-XH-A (LCSC C158012), coil of the pre-charge relay",
    "J39": "1 x 5 pin header, 2.54 mm, programming (battery-side controller)",
    "J40": "JST B2P-VH, 15 V from the battery-fed isolated supply module",
    "J41": "JST B2P-VH, 15 V from the rail-fed start-up supply module",
    "J42": "JST B2P-VH, switched 12 V to the relays of the AC board",
    "J49": "1 x 5 pin header, 2.54 mm, programming (rail-side controller)",
    "J50": "2 x 10 pin shrouded box header, 2.54 mm (ribbon to the rail and solar board)",
    "J51": "2 x 8 pin shrouded box header, 2.54 mm (ribbon to the output bridge board)",
    "J52": "2 x 17 pin shrouded box header, 2.54 mm (ribbon to the AC board)",
    **{f"J{i}": f"JST B2P-VH-B, switched 15 V gate-drive supply to battery stage {i - 52}" for i in (53, 54, 55)},
    "J56": "JST B4B-XH-A, earth-leakage sensor",
    "J60": "JST B4B-XH-A, isolated link and 5 V to the display",
    "C30": "220 uF 25 V electrolytic, 8 mm diameter, 3.5 mm pitch, 105 C",
    "C40": "220 uF 25 V electrolytic, 8 mm diameter, 3.5 mm pitch, 105 C",
}
PARTS = {
    ("AO3400A", "SOT-23"): ("C20917", "AO3400A", ""),
    ("AO3401A", "SOT-23"): ("C15127", "AO3401A", ""),
    ("MCP6002", "SOIC-8"): ("C7377", "MCP6002T-I/SN", ""),
    ("SS34", "D_SMA"): ("C8678", "SS34", ""),
    ("TPS54202", "SOT-23-6"): ("C191884", "TPS54202DDCR", ""),
    ("AMS1117-3.3", "SOT-223"): ("C6186", "AMS1117-3.3", ""),
    ("LM339", "SOIC-14"): ("C7948", "LM339DR", ""),
    ("74HC4051", "TSSOP-16"): ("C5645", "74HC4051PW,118", ""),
    ("SN65HVD230", "SOIC-8"): ("C12084", "SN65HVD230DR", ""),
    ("6k8", "R_0603"): ("C23212", "0603WAF6801T5E", ""),
    ("1M", "R_0603"): ("C22935", "0603WAF1004T5E", ""),
    ("120", "R_0603"): ("C22787", "0603WAF1200T5E", ""),
    ("18p", "C_0603"): ("C1647", "CL10C180JB8NNNC", "50 V C0G"),
    ("22u", "C_0805"): ("C45783", "CL21A226MAQNNNE", "25 V"),
    ("CLEAR TRIP", "TS-1187A"): ("C318884", "TS-1187A-B-A-B", ""),
}
MAKERS = {"STM32G474RET6": "STMicroelectronics STM32G474RET6 (LQFP-64)",
          "ISO7721FDWV": "Texas Instruments ISO7721FDWVR (reinforced isolator, wide body; outputs low without supply)",
          "ISO1042DWV": "Texas Instruments ISO1042DWVR (isolated CAN transceiver, wide body)",
          "INA181A2": "Texas Instruments INA181A2IDBVR (gain 50)",
          "10uH 3A": "10 uH, 3 A or more, shielded, 6 x 6 mm (Taiyo Yuden NR6045T100M class)",
          "SMAJ5.0A": "SMAJ5.0A", "0.5A resettable": "0.5 A hold resettable fuse, 1812, 13 V or more"}

if __name__ == "__main__":
    jlcpcb.export(HERE, "control", hand=HAND, parts=PARTS, makers=MAKERS)
