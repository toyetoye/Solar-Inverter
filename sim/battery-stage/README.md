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
| Rail voltage | 4.2 × battery voltage, kept between 380 and 470 V (chosen design); fixed 420 V for comparison |
| Turns ratio (rail side : battery side) | 4.2 |
| Series inductance, seen from the battery side | 3.5 µH (62 µH if placed on the rail side) |
| Switching frequency | 50 kHz |

## Findings

With the rail following the battery:

- The stage delivers 4 kW in both directions across 80 to 117 V, with the phase shift between 22° and 50°.
- At 4 kW the battery-side current is 39 to 61 A RMS, highest at low battery. Conduction loss is 77 to 181 W (1.9% to 4.5%).
- At 400 W the current is 4 to 10 A RMS. One bridge still loses soft switching at light load.

Compared with a fixed 420 V rail:

- Light-load current at the ends of the battery range falls by 40% to 60% (80 V: 17.3 to 10.1 A; 117 V: 14.4 to 5.4 A).
- Full-power loss with a full battery falls by about 15% (117 V: 91 to 77 W).
- Full-power loss with a nearly empty battery rises by about 9% (80 V: 167 to 181 W), because the lower rail needs a larger phase shift.

## What this means for the design

- The rail follows the battery voltage. It is a software setting, so the rule can depend on load: follow the battery at light and medium load, and hold the rail at about 420 V when the battery is below 90 V and the load is high. Below 90 V the battery is under 10% charged and the large loads are already shed, so this case is rare.
- The rail target must also stay above the grid peak (about 360 V on a high grid) and above what the solar strings need. The highest of the three wins.
- The series inductor is better placed on the rail side, where the current is about a quarter as large.
- At light load, running one stage instead of three keeps each running stage in its efficient range.

## Limits of this model

Switches are ideal apart from on-resistance. Switching loss, core loss, capacitor loss and control loops are not modelled. The rail is a fixed voltage source.
