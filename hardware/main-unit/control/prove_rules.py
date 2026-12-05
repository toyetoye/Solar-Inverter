#!/usr/bin/env python3
"""Check that the control board's spacing rules are live. Run after make_pcb.py:  python3 prove_rules.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "common"))
import prove_rules

sys.exit(0 if prove_rules.prove(HERE, "control", [
    ("a battery-side track inside the strip, closer than 8 mm to the rail side", "B", 115.0, 100.0, 116.5, 100.0, "/BGND", "isolation barrier B to R"),
    ("a rail-side track inside the display strip, closer than 8 mm to the display corner", "B", 199.0, 20.0, 200.5, 20.0, "/RGND", "isolation barrier R to S"),
    ("a battery-negative track closer than 1 mm to the battery-voltage sense terminal", "B", 52.1, 140.5, 52.1, 142.5, "/BGND", "groups on side B"),
]) else 1)
