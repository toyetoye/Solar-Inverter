#!/usr/bin/env python3
"""Ordering files for the rail and solar board. Run after make_pcb.py:  python3 make_jlcpcb.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "common"))
import jlcpcb

HAND = {
    "Q1": "650 V 50 A IGBT, TO-247. Insulating pad, bolt to the heatsink first, then solder", "Q2": "650 V 50 A IGBT, TO-247. As Q1",
    "D1": "650 V 30 A silicon-carbide diode, two halves, common cathode, TO-247-3 (C3D30065D class)", "D3": "As D1",
    "D2": "600 V 30 A fast diode, two halves, common cathode, TO-247-3 (MUR3060WT class)", "D4": "As D2",
    "J1": "2 x 10 pin shrouded box header, 2.54 mm (ribbon to the control board)",
    "J2": "JST B2B-XH-A (LCSC C158012), heatsink temperature sensor",
    "RV1": "Varistor, 20 mm disc, 550 V DC class (S20K420 class)", "RV2": "As RV1",
    **{f"C{i}": "1,200 uF 315 V snap-in electrolytic, 35 mm diameter, 10 mm pins, 105 C" for i in range(11, 27)},
    **{f"J{i}": "no part: plated hole for an M5 bolt and ring lug" for i in range(3, 11)},
    **{f"J{i}": "no part: plated hole for an M4 bolt and ring lug" for i in range(11, 21)},
}
MAKERS = {"UCC27524D": "Texas Instruments UCC27524DR", "INA181A2": "Texas Instruments INA181A2IDBVR (gain 50)",
          "800V 2A MOSFET": "800 V, 2 A or more, DPAK (STD3NK80Z class)", "18V": "BZT52C18, 18 V zener, SOD-123",
          "330k": "330 kOhm 1% 1206, 200 V working", "150k": "150 kOhm 1% 1206, 200 V working",
          "2m 3W": "2 milliohm 1% 3 W 2512 current-sense resistor", "47R": "47 ohm 1% 0805", "100n 1kV": "100 nF 1 kV X7R 1812"}

if __name__ == "__main__":
    jlcpcb.export(HERE, "rail", hand=HAND, makers=MAKERS)
