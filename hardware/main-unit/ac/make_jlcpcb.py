#!/usr/bin/env python3
"""Ordering files for the AC board. Run after make_pcb.py:  python3 make_jlcpcb.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "common"))
import jlcpcb

HAND = {
    **{f"K{i}": "Panasonic ALFG2PF12 relay: 33 A, 12 V coil, contact gap 1.5 mm or more" for i in (1, 2, 3)},
    **{f"U{i}": "Allegro ACS758LCB-050B-PFF-T current sensor (50 A, both directions)" for i in (1, 2, 3)},
    "U4": "Allegro ACS758LCB-100B-PFF-T current sensor (100 A, both directions)",
    **{f"C{i}": "4.7 uF 310 V AC class X2 film capacitor, humidity-rated grade, 37.5 mm pitch, box 41.5 x 24 mm or smaller"
       for i in range(40, 46)},
    "C3": "100 uF 25 V electrolytic, 6.3 mm diameter, 2.5 mm pitch, 105 C",
    "RV1": "Varistor, 20 mm disc, 300 V AC class (S20K300 class)",
    **{f"R{i}": "1 megohm high-voltage resistor, 3.5 kV, axial, 15 mm pitch (Vishay VR37 class)" for i in range(70, 76)},
    "J1": "2 x 17 pin shrouded box header, 2.54 mm (ribbon to the control board)",
    "J2": "JST B2P-VH, 12 V relay supply", "J3": "JST B6B-XH-A, coils of the relays off the board",
    "J4": "JST B2B-XH-A (LCSC C158012), monitoring contact of the neutral-to-earth relay",
    "J5": "JST B2B-XH-A (LCSC C158012), inductor temperature sensor", "J6": "As J5",
    **{f"J{i}": "no part: plated hole for an M5 bolt and ring lug" for i in range(10, 20)},
    **{f"J{i}": "no part: plated hole for an M4 bolt and ring lug" for i in range(20, 27)},
}
PARTS = {
    ("AO3400A", "SOT-23"): ("C20917", "AO3400A", ""),
    ("MCP6002", "SOIC-8"): ("C7377", "MCP6002T-I/SN", ""),
    ("SS14", "D_SMA"): ("C2480", "SS14", ""),
}
MAKERS = {"AMC3301": "Texas Instruments AMC3301DWER (isolated amplifier with its own supply)",
          "800V 2A MOSFET": "800 V, 2 A or more, DPAK (STD3NK80Z class)",
          "330k": "330 kOhm 1% 1206, 200 V working", "2m 3W": "2 milliohm 1% 3 W 2512 current-sense resistor"}

if __name__ == "__main__":
    jlcpcb.export(HERE, "ac", hand=HAND, parts=PARTS, makers=MAKERS)
