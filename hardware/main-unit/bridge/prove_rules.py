#!/usr/bin/env python3
"""Check that the bridge board's spacing rule is live. Run after make_pcb.py:  python3 prove_rules.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "common"))
import prove_rules

sys.exit(0 if prove_rules.prove(HERE, "bridge", [
    ("a rail-negative track closer than 2.5 mm to an output-A transistor pad", "F", 14.5, 5.2, 23.0, 5.2, "/RGND", "groups on side R"),
]) else 1)
