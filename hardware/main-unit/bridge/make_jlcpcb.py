#!/usr/bin/env python3
"""Ordering files for the output bridge board. Run after make_pcb.py:  python3 make_jlcpcb.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "common"))
import jlcpcb

HAND = {
    **{f"Q{i}": "650 V 75 A IGBT with diode, TO-247-3. Insulating pad, bolt to the heatsink first, then solder" for i in range(1, 11)},
    **{f"PS{i}": "Murata MGJ2D151505SC: 15 V in, +15 V and -5 V out, 2 W, isolated gate-drive supply" for i in range(1, 5)},
    **{f"C{i}": "10 uF 630 V film capacitor, 27.5 mm pitch, box 31.5 x 20 mm or smaller" for i in range(40, 44)},
    "U5": "Allegro ACS758LCB-100B-PFF-T current sensor (100 A, both directions)",
    "J1": "2 x 8 pin shrouded box header, 2.54 mm (ribbon to the control board)",
    "J2": "JST B2B-XH-A (LCSC C158012), heatsink temperature sensor",
    **{f"J{i}": "no part: plated hole for an M5 bolt and ring lug" for i in range(3, 9)},
}
MAKERS = {"UCC21520DW": "Texas Instruments UCC21520DWR (reinforced isolation, wide body)", "SMAJ18CA": "SMAJ18CA, 18 V two-way, SMA",
          "6R8": "6.8 ohm 1% 1206, pulse-rated", "100n 1kV": "100 nF 1 kV X7R 1812"}

if __name__ == "__main__":
    jlcpcb.export(HERE, "bridge", hand=HAND, makers=MAKERS)
