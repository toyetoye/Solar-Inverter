#!/usr/bin/env python3
"""Check that the stage board's spacing rules are live. Run after make_pcb.py:  python3 prove_rules.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "common"))
import prove_rules

sys.exit(0 if prove_rules.prove(HERE, "stage", [
    ("a battery-side track laid across the isolation strip", "F", 148.0, 80.0, 163.0, 80.0, "/BGND", "isolation barrier"),
    ("a battery-negative track 0.6 mm from a battery-positive pad", "F", 90.0, 36.1, 99.0, 36.1, "/BGND", "groups on side B"),
    ("a rail-negative track 1.2 mm from a switching-node pad", "F", 188.0, 45.5, 196.0, 45.5, "/RGND", "groups on side R"),
]) else 1)
