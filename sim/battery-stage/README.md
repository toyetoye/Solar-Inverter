# Battery stage simulation

Simulates one 4.3 kW two-way battery stage (dual active bridge) across the battery voltage range. Three such stages feed the rail.

## How to run

```bash
python3 run_dab.py
```

This needs ngspice and takes about two minutes. It rewrites `results.md`. The netlist template `dab.cir.tmpl` also opens in LTspice once the `@NAME@` placeholders are replaced with numbers.

## Design values used

| Item | Value |
|---|---|
| Stage power | 4.3 kW, so that three stages give 12 kW at the output from the battery alone |
| Rail voltage | 4.2 × battery voltage, kept between 420 and 470 V |
| Turns ratio (rail side : battery side) | 4.2 |
| Series inductance, seen from the battery side | 3.0 µH target, checked at 2.4 and 3.6 µH. Built as an inductor on the rail side, and modelled there |
| Transformer magnetising inductance | 90 µH on the battery winding, from the design in `hardware/magnetics/` |
| Winding resistances | 5 mΩ on the battery side and 49 mΩ on the rail side, including the series inductor and the blocking capacitors |
| Switching frequency | 50 kHz |
| Battery-side switches | 6 mΩ per position (two 12 mΩ parts in parallel, hot) |
| Rail-side switches | 150 mΩ (an 80 mΩ part at working temperature) |
| Battery-side capacitors | Four 470 µF electrolytics (about 200 mΩ each) and two 40 µF film parts |
| Blocking capacitors | 40 µF on the battery winding, 4.4 µF on the rail winding |
| Battery cable and fuse | 15 mΩ and 2 µH |

## Findings

Full power (4.3 kW), rail following the rule:

- The stage delivers full power in both directions from 80 to 117 V, with the phase shift between 17° and 32°. Both bridges switch softly at every full-power point.
- Battery-side current is 42 to 61 A RMS, highest at 80 V. Peak current is 47 to 89 A.
- Loss inside the stage is 52 to 108 W (1.2% to 2.5%). This counts conduction only; switching and core losses come on top, and `sim/thermal/` estimates them.

Capacitors:

- The film capacitors take most of the ripple: 8 to 11 A RMS each. The electrolytics take 0.9 to 1.9 A RMS each.
- The film parts must therefore be rated for at least 15 A RMS each. The first design had no film capacitors, and the electrolytics alone would have overheated.

Solar holding the rail at 470 V while the battery is low:

- At 80 V the peak current rises to 104 A and the battery bridge loses soft switching. Loss rises to 122 W.
- At 400 W in this condition the stage circulates 33 A RMS and loses 49 W, which is a poor 89%.
- This case needs the second control variable (a phase shift inside the rail bridge) or a reduced power limit. The inductor must not saturate below 120 A.

Series inductance 20% off target:

- The stage still reaches full power at 80 V in all three cases, with the phase shift between 24° and 42°.
- The most it can deliver at 80 V is 5.8 kW with the highest inductance and 9.1 kW with the lowest. The over-current trip, not the inductance, has to limit fault power.

Light load:

- At zero phase shift the stage still sends about 800 W to the rail with a full battery. The dead time acts as a hidden phase shift of a few degrees.
- Power is zero near −3°, and the curve bends there. The stage still circulates about 10 A RMS on the battery side at that point: this is the transformer's magnetising current. A fixed table of phase shift against power would be wrong at light load.
- At 400 W with the battery and rail well matched (100 V, 420 V), the rail bridge does not switch softly. The battery bridge does, helped by the magnetising current.
- So the control loop must work on measured current, not on a calculated phase. Below about 500 W per stage the plan is to run one stage and switch it on and off in bursts.

## What this means for the design

- The rail rule is 4.2 × battery voltage within 420 to 470 V. The earlier 380 V lower limit is gone: it left no margin above a high grid and gained little.
- Each stage carries two 40 µF film capacitors next to the bridge, in addition to the electrolytics.
- Both windings have a blocking capacitor, and each stage has a current sensor that reads DC, so a small timing error cannot walk the transformer into saturation.
- The inductor and transformer are specified for a 120 A peak on the battery side. As designed in `hardware/magnetics/`, the inductor holds its value to 126 A (30 A on the rail side) and saturates near 164 A.
- Light-load control (one stage running, burst mode, second control variable) is a firmware requirement, not an option.

## Limits of this model

- Switches are ideal apart from on-resistance and a fixed capacitance. Switching loss and core loss are not modelled.
- The transformer core cannot saturate in the model, so it shows that the blocking capacitors pass the right current, not that they prevent saturation.
- The rail is a fixed voltage source. The 100 Hz ripple that the output stage puts on the rail is not included.
- There are no control loops. Each case is run at a fixed phase shift until it settles.
