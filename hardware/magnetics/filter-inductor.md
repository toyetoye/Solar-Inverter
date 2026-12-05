# Output filter inductor

Two per unit: one in the live line and one in the neutral line between the bridge and the filter capacitors. Calculated, not yet built. Figures come from [results.md](results.md), section 4.

![Section through both legs](drawings/filter-inductor.png)

## Specification

| | |
|---|---|
| Inductance | 0.35 mH, 0.33 to 0.37 mH accepted |
| Current | 55 A RMS at 50 Hz (78 A peak), with 20 kHz ripple of up to 8 A peak to peak |
| Saturation | 1.13 T at 78 A, 1.31 T at 90 A. The inductance begins to fall at about 90 A |
| Voltage | Up to 500 V to earth |
| Wire resistance | 7.3 mΩ hot, 5.6 mΩ at 20 °C |
| Heat | 37 W at 55 A: 22 W from the 50 Hz current and about 15 W from the ripple. The 15 W is there whenever the output is on |
| Temperature rise | About 39 K in still air by the surface-area rule. The temperature study uses a more cautious figure and finds a hot spot of 107 °C in a 50 °C room at 12 kW, against a limit of 120 °C |
| Size and weight | About 87 × 59 × 121 mm, 2.5 kg |

## Materials for one

- 1 amorphous cut core AMCC-125: two U-shaped halves. Window 25 × 83 mm, strip width 35 mm, build 19 mm.
- 2 coil formers for AMCC-125.
- 7.8 m of enamelled flat copper wire 5.6 × 4.0 mm, grade 2.
- Aramid paper 0.5 mm for the spacer under the wire and between the layers.
- 2 strips of pressboard or glass-epoxy, 12 mm wide and 4 mm thick, long enough to go once round the coil former.
- Glass-epoxy sheet for the gap spacers, about 2.8 mm in each leg.
- Tape, a steel band, varnish, one 10 kΩ temperature sensor on a lead.

## Winding

Wind two identical coils, one on each coil former. The wire lies flat: its 5.6 mm side along the former, its 4.0 mm side building outward.

1. **Spacer.** Wrap 2 turns of 0.5 mm aramid paper round the former (1 mm in all).
2. **Clear band.** Fix the 12 mm strip round the middle of the former, where the core's gap will be.
3. **Inner layer.** Wind 5 turns on one side of the strip, cross over the strip, and wind 5 turns on the other side. No copper lies over the gap in this layer.
4. One turn of 0.2 mm insulation over the layer.
5. **Outer layer.** Wind 12 turns back across the full width, over the strip as well.
6. Leave 200 mm leads. Mark the start. Wind both coils in the same direction.
7. Tape the temperature sensor to the outer layer of one coil. Cover with 2 turns of tape.
8. Check the depth on the narrow faces, which face each other inside the window: 9.5 mm calculated, 10.3 mm available. The wire will bow outward on the two wide faces; that does no harm, because those faces are outside the window.

## Core and gap

1. Slide one coil onto each leg of one core half. Put a spacer on each cut face and fit the other half. Check that the clear bands sit over the gaps.
2. Join the coils in series so that their fields add: with both wound the same way and both starts at the same end, join the two finishes. Braze or crimp the joint; it carries 55 A.
3. Measure the inductance at 1 kHz and adjust the spacers, the same in both legs, to 0.33 to 0.37 mH. The calculation says about 2.8 mm in each leg; expect to end between 2.2 and 3.4 mm.
4. Band the core tightly, glue the spacers, varnish the whole inductor.

## Tests

| Test | Pass |
|---|---|
| Inductance at 1 kHz | 0.33 to 0.37 mH |
| Resistance at 20 °C, four-wire | 5.6 mΩ ± 10% |
| Insulation, winding to core | 2.5 kV AC for 60 s |
| First part only: current ramp from a capacitor bank | Straight to 78 A; no more than 20% steeper at 90 A |
| First part only: output on with no load for one hour | Note the winding and core temperatures. This measures the ripple heat directly |
| First part only: 12 kW until settled | Winding below 120 °C |

## Notes

- This is the part with the least temperature margin in the unit, and the ripple heat is its least certain figure. If the no-load test shows much more than 15 W per inductor (a rise of more than about 20 K in still air), the next step is a larger core with fewer turns, which lowers the field at the gaps.
- If 5.6 × 4.0 mm wire cannot be had, 5.6 × 3.55 mm fits with a 1.5 mm spacer. The resistance is then 8.3 mΩ hot and the heat at 55 A about 40 W.
- `results.md` shows what the clear band is worth: about 4 W per inductor.
- The flux at 90 A is 84% of what the alloy can carry. The bridge's hardware trip is set at 97 A, where the flux is 1.41 T: the inductance has started to fall by then, but the core is not saturated.
- Mount it with the gaps at least 10 mm from any steel, and where fan air reaches it.
- Amorphous cores can hum at 100 Hz under 50 Hz current. Tight banding and varnish reduce it.
