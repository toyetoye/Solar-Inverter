# Battery stage simulation

Simulates one 4 kW two-way battery stage (dual active bridge) across the battery voltage range.

## How to run

```bash
python3 run_dab.py
```

This needs ngspice. It rewrites `results.md`. The netlist template `dab.cir.tmpl` also opens in LTspice once the `@NAME@` placeholders are replaced with numbers.

## Design values used

| Item | Value |
|---|---|
| Rail voltage | 420 V |
| Turns ratio (rail side : battery side) | 4.2 |
| Series inductance, seen from the battery side | 3.5 µH (62 µH if placed on the rail side) |
| Switching frequency | 50 kHz |

## Findings

- The stage delivers 4 kW in both directions across 80 to 117 V, with the phase shift between 25° and 43°.
- At 4 kW the battery-side current is 43 to 58 A RMS, highest at low battery. Conduction loss is 91 to 167 W (2.3% to 4.2%).
- When the battery voltage times the turns ratio matches the rail (100 V and 420 V), light-load current is small: 4 A RMS at 400 W.
- When they do not match (80 V or 117 V), a large current circulates even at light load: 14 to 17 A RMS at 400 W, and one bridge loses soft switching.

## What this means for the design

- Letting the rail follow the battery voltage (rail = turns ratio × battery voltage, kept between about 380 and 470 V) would remove most of the circulating current. This needs checking against the 500 V capacitor rating and the solar input range.
- The series inductor is better placed on the rail side, where the current is about a quarter as large.
- At light load, running one stage instead of three keeps each running stage in its efficient range.

## Limits of this model

Switches are ideal apart from on-resistance. Switching loss, core loss, capacitor loss and control loops are not modelled. The rail is a fixed voltage source.
