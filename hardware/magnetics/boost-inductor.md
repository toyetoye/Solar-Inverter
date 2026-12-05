# Solar boost inductor

Two per unit, one for each string of panels. Calculated, not yet built. Figures come from [results.md](results.md), section 3.

![Section through both legs](drawings/boost-inductor.png)

## Specification

| | |
|---|---|
| Inductance | 0.80 mH, 0.76 to 0.84 mH accepted |
| Current | 18 A steady (20 A at most), with 20 kHz ripple of 4 to 7 A peak to peak |
| Saturation | 0.95 T at 28 A. Inductance holds to about 38 A; the solar stage's hardware trip is at 29 A |
| Voltage | Up to 500 V to earth |
| Wire resistance | 26 mΩ hot, 20 mΩ at 20 °C |
| Heat | 16 W with the panels at 378 V, 22 W at 330 V (hot panels), 31 W in the worst case of 235 V |
| Temperature rise | 26 to 34 K in still air by the surface-area rule; less with the fans |
| Size and weight | About 72 × 50 × 102 mm, 1.2 kg |

## Materials for one

- 1 amorphous cut core AMCC-63: two U-shaped halves. Window 20 × 70 mm, strip width 30 mm, build 16 mm.
- 2 coil formers for AMCC-63.
- 8.8 m of litz wire, 100 strands of 0.3 mm, wrapped, no more than 3.9 mm across.
- Glass-epoxy sheet for the gap spacers, about 1.5 mm in each leg.
- Tape, a steel band or banding tape, varnish.

## Winding

Wind two identical coils, one on each coil former.

1. Wind 30 turns of litz wire in 2 layers: 16 turns in the first layer, 14 in the second, laid in the grooves of the first. Wind both coils in the same direction.
2. Leave 200 mm leads. Mark the start of each coil.
3. Cover with 2 turns of tape.
4. Check the depth: it must be no more than 8.0 mm, because the two coils face each other inside a 20 mm window. If the wire supplied is too thick for this, use 90 strands of 0.3 mm instead; the resistance rises to 29 mΩ.

Litz wire is needed here. The field at each gap would lose about 15 W in a solid 3 mm wire, against about 1 W in litz.

## Core and gap

1. Slide one coil onto each leg of one core half. Put a spacer on each of the two cut faces and fit the other half.
2. Join the coils in series so that their fields add: with both coils wound the same way and both starts at the same end of the core, join the two finishes and use the two starts as the terminals.
3. Measure the inductance at 1 kHz. The right connection gives close to 0.8 mH. The wrong one gives a small fraction of that.
4. Adjust the spacers, the same in both legs, until the inductance is 0.76 to 0.84 mH. The calculation says about 1.5 mm in each leg; expect to end between 1.2 and 1.8 mm.
5. Band the core tightly, glue the spacers, and varnish the whole inductor. The cut faces of an amorphous core rust if left bare.

## Tests

| Test | Pass |
|---|---|
| Inductance at 1 kHz | 0.76 to 0.84 mH |
| Resistance at 20 °C, four-wire | 20 mΩ ± 10% |
| Insulation, winding to core | 2.5 kV AC for 60 s |
| First part only: current ramp from a capacitor bank | Straight to 28 A |
| First part only: temperature at full sun | Winding and core below 120 °C; no hot band on the wire at the gaps |

## Notes

- More than half of the heat at 330 V comes from the ripple: the core itself, the core faces at the gaps, and the wire next to the gaps. The gap figures are rough estimates. The temperature test on the first part is the check.
- Mount it with the gaps at least 10 mm from any steel.
- The core and coils are at rail voltage with respect to earth through the wire insulation and the coil former only. Do not let the core touch the case unless it is deliberately bonded to earth.
