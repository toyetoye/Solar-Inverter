#!/usr/bin/env python3
"""Check that the rail board's spacing rule is live. Run after make_pcb.py:  python3 prove_rules.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "common"))
import prove_rules

sys.exit(0 if prove_rules.prove(HERE, "rail", [
    ("a rail-negative track closer than 2.5 mm to a solar-positive pad", "F", 36.0, 13.8, 57.0, 13.8, "/RGND", "groups on side R"),
]) else 1)
