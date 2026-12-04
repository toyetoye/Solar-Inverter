#!/usr/bin/env python3
"""Ordering files for the battery power stage board. Run after make_pcb.py:  python3 make_jlcpcb.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "common"))
import jlcpcb

HAND = {
    **{f"Q{i}": "IRFP4668PbF, TO-247. Bend the leads and bolt to the heatsink with an insulating pad BEFORE soldering" for i in range(1, 9)},
    **{f"Q{i}": "650 V 80 mOhm fast-body-diode MOSFET, TO-247 (see the parts list). Insulating pad, bolt first, then solder" for i in range(9, 13)},
    "U5": "Allegro ACS758LCB-100B-PFF-T current sensor",
    "J1": "2 x 8 pin shrouded box header, 2.54 mm (ribbon to the control board)",
    "J2": "JST VH B2P-VH-B (15 V gate supply, rail side)",
    "J3": "JST B2B-XH-A (LCSC C158012), heatsink temperature sensor", "J4": "JST B2B-XH-A (LCSC C158012), transformer temperature sensor",
    **{f"J{i}": "no part: plated hole for an M5 bolt and ring lug" for i in (5, 6, 7, 8)},
    **{f"J{i}": "no part: plated hole for an M4 bolt and ring lug" for i in (9, 10, 11, 12)},
}
MAKERS = {"IRS21867S": "Infineon IRS21867STRPBF", "UCC21520DW": "Texas Instruments UCC21520DWR (reinforced isolation)",
          "ES1J": "ES1J, 600 V 1 A fast diode, SMA", "15V": "BZT52C15, 15 V zener, SOD-123", "18V": "BZT52C18, 18 V zener, SOD-123",
          "4R7": "4.7 ohm 1% 1206", "100k": "100 kOhm 1% 2512, rated 200 V or more", "100n 1kV": "100 nF 1 kV X7R 1812",
          "1u 250V": "1 uF 250 V X7R 1812"}

if __name__ == "__main__":
    jlcpcb.export(HERE, "stage", hand=HAND, makers=MAKERS)
