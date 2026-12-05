#!/usr/bin/env python3
"""Check that the AC board's spacing rules are live. Run after make_pcb.py:  python3 prove_rules.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "common"))
import prove_rules

sys.exit(0 if prove_rules.prove(HERE, "ac", [
    ("a rail-negative track closer than 2.5 mm to the output 1 terminal", "F", 29.5, 6.0, 29.5, 14.0, "/RGND", "groups on side R"),
    ("a rail-negative track closer than 8 mm to the earth copper", "B", 24.0, 141.0, 27.0, 141.0, "/RGND", "isolation barrier"),
]) else 1)
