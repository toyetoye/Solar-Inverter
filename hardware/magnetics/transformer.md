# Battery-stage transformer

Three per unit. Calculated, not yet built. Figures come from [results.md](results.md), section 1.

![Section through one window of the core](drawings/transformer.png)

## Specification

| | |
|---|---|
| Power | 4.3 kW continuous in either direction, 5.2 kW for 1 second |
| Frequency | 50 kHz, square wave on both windings |
| Battery winding | 5 turns. 80 to 117 V (trip at 130 V). 61 A RMS continuous, 76 A RMS for 1 second, 106 A peak |
| Rail winding | 21 turns. 420 to 470 V (500 V at most). 15 A RMS continuous, 18 A RMS for 1 second |
| Ratio | 4.20 |
| Magnetising inductance | 90 µH on the battery winding, 72 to 108 µH accepted |
| Leakage inductance | About 1.5 µH seen from the rail winding, 1 to 3 µH accepted |
| Insulation between the windings | Reinforced, for 500 V working. This is the barrier between the battery and the mains side |
| Heat | 17 W with a low battery to 20 W with a full one. Up to 26 W if the ferrite is at its guaranteed worst |
| Temperature rise | About 40 K with the fans running, about 100 K in still air |
| Weight | About 0.6 kg |

## Materials for one

- 2 core halves E 65/32/27 in N87 or N97, no gap.
- 1 coil former for E 65/32/27, one section, with its clamps.
- 3.3 m of triple-insulated litz wire, 420 strands of 0.1 mm, about 3.15 mm over the insulation.
- 0.75 m of soft copper foil 38 × 0.25 mm. Foil from 0.20 to 0.30 mm serves; thinner or thicker runs hotter.
- 2 pieces of tinned copper strip 15 × 1.5 mm, 120 mm long.
- Polyester or polyimide tape 0.06 mm thick, 40 mm wide.
- 3 pieces of 0.05 mm polyimide film to cover the leg faces.
- One 10 kΩ temperature sensor on a lead.

## Winding

The coil former has two ends that stay outside the core. Call one the rail end and the other the battery end. All litz wire ends leave at the rail end. Both foil ends leave at the battery end.

1. **Rail winding, first half.** Start at the rail end, leaving 150 mm of lead. Wind 10 turns of litz wire in one even layer, centred between the flanges. Do not cut the wire. Bring it out at the rail end and park the spool.
2. Cover the layer with 2 turns of tape.
3. **Prepare the foil.** Round the corners and remove every burr from the edges: a sharp edge will cut the insulation next to it. Solder one copper strip across the full width of the foil at each end, pointing out toward the battery end. Cover each joint with tape.
4. **Battery winding.** Wind 5 turns of foil, centred, in the same direction as the litz wire. Wind one layer of tape in with the foil so that tape separates every turn from the next. Place the start and finish joints on the battery end of the coil, outside the core, so their thickness does not use up room inside the core window.
5. Cover the foil with 2 turns of tape.
6. **Rail winding, second half.** Continue with the parked wire, in the same direction. The wire passes from the first half to the second across the rail end of the coil, outside the core; sleeve that length. Wind 11 turns in one even layer. Finish at the rail end with 150 mm of lead.
7. Tape the temperature sensor to the middle of the outer layer and cover everything with 3 turns of tape.
8. Check the depth of the winding on the two faces that go inside the core: 8.3 mm calculated, 10.2 mm available.

## Core

1. Put a piece of 0.05 mm polyimide film on the three leg faces of one core half.
2. Fit both halves into the coil former and clamp them.
3. Measure the inductance of the foil winding at 10 kHz. It should be 72 to 108 µH. Too high: add a second film. Too low: check that the halves are seated and clean.
4. Dip in varnish, or brush varnish on the winding, and cure. Keep varnish off the mating faces.

## Marking and connection

- Mark the start of each winding with a dot. The start of the rail winding is the lead of step 1; the start of the battery winding is the inner foil end.
- Battery winding: the two copper strips, drilled for M5, bolt to lugs J7 and J8 of the stage board.
- Rail winding: one lead goes to the series inductor and the inductor's other lead to lug J11 (M4). The second transformer lead goes to lug J12. Strip the litz wire in a solder pot and crimp or solder a ring terminal.
- Temperature sensor: to J4 of the stage board.
- Keep bare metal of the battery side and bare metal of the rail side at least 8 mm apart everywhere, the same rule as on the boards.

## Tests

| Test | Pass |
|---|---|
| Ratio at 10 kHz | 4.20 ± 1% |
| Inductance of the foil winding, 10 kHz | 72 to 108 µH |
| Leakage: inductance of the litz winding with the foil ends shorted together, 50 kHz | 1 to 3 µH. Write the figure down: it adds to the series inductor |
| Resistance at 20 °C, four-wire | Foil 1.2 mΩ, litz 15 mΩ, each ± 10% |
| Insulation between windings | 3 kV AC for 60 s, no breakdown |
| Insulation, each winding to the core | 1.5 kV AC for 60 s |

## Notes

- With a full battery the core carries 0.22 T; at the 130 V trip, 0.24 T. The blocking capacitors on both windings keep steady current out of the transformer. Without them about 3 A of steady current on the battery winding would take the core close to saturation.
- If the leakage measures above 3 µH, the litz layers are probably not lying evenly over the foil.
- If triple-insulated litz wire cannot be bought, the transformer has to be redesigned with ordinary litz wire, three layers of tape between the windings and tape margins at the flanges. Ordinary litz wire with the build above does not give a safe barrier.
