# Battery-stage series inductor

Three per unit, one in series with the rail winding of each transformer. Calculated, not yet built. Figures come from [results.md](results.md), section 2.

![Section through one window of the core](drawings/series-inductor.png)

## Specification

| | |
|---|---|
| Inductance | 51.8 µH, 48 to 55 µH accepted. With the transformer's leakage the stage should total 53 µH ± 10% |
| Current | 15 A RMS continuous, 18 A RMS for 1 second, 26 A peak. All of it at 50 kHz |
| Saturation | Inductance holds to 30 A; the core saturates near 39 A. Seen from the battery side these are 126 A and 164 A, against the 120 A the circuit simulation asks for |
| Voltage | On the rail side: up to 500 V to earth |
| Heat | 6 to 8 W with the battery at 96 V or above, rising to 14 W with the battery at 80 V |
| Temperature rise | About 28 K at 14 W with the fans running |
| Weight | About 0.5 kg |

## Materials for one

- 1 core half E 65/32/27 in N87 with the centre leg ground back 2.5 mm, and 1 plain half. Together they give 360 nH per turn squared.
- 1 coil former for E 65/32/27, the same as the transformer's.
- 2.3 m of the transformer's triple-insulated litz wire.
- Aramid paper 0.5 mm, 40 mm wide, to build a 3 mm spacer.
- Tape 0.06 mm.

## Winding

1. **Spacer.** Wrap aramid paper round the coil former until it is 3 mm thick, and tape it. The spacer holds the wire away from the gap, where the field would heat it.
2. Wind 12 turns of litz wire in 2 layers of 6, centred along the former so that the turns sit over the gap. Leave 150 mm leads, both at the same end.
3. Cover with 3 turns of tape.
4. Check the depth: 9.6 mm calculated, 10.2 mm available. If the wire is thicker than 3.15 mm, make the spacer 2 mm.

## Core

1. Fit the two halves with nothing between the outer legs. The gap is in the centre leg only. Do not add spacers.
2. Clamp, then measure the inductance at 10 kHz: 48 to 55 µH.
3. Varnish as for the transformer.

## Tests

| Test | Pass |
|---|---|
| Inductance at 10 kHz | 48 to 55 µH |
| Resistance at 20 °C, four-wire | 9.4 mΩ ± 10% |
| Insulation, winding to core | 1.5 kV AC for 60 s |
| First part only: current ramp from a capacitor bank | Straight to 30 A |

## Notes

- The stage is designed for 53 µH ± 20% in total. A stage with too little inductance draws higher peak currents; one with too much cannot deliver full power from a low battery.
- Most of the heat is in the ferrite and depends on the peak current, which is highest when the battery is low.
- Twelve turns with the 2.5 mm gap is the coolest of the three standard gaps for this core. `results.md` compares 10 turns with a 1.5 mm gap and 15 turns with a 4 mm gap.
