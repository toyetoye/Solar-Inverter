# Transformers and inductors

The wound parts of the main unit, designed to the point where a winding shop can make them: core, turns, wire, gap, insulation, expected heat and the tests each part must pass.

Nothing here has been built or measured. Every figure is calculated from datasheet values by `design.py`, which writes `results.md` and the drawings. Make one of each part first and test it before winding the rest.

## The parts

| Part | Per unit | Core | Winding | Heat at full power | Build sheet |
|---|---|---|---|---|---|
| Battery-stage transformer, 4.3 kW, ratio 4.2 | 3 | Ferrite E 65/32/27, N87 | 5 turns of copper foil 38 × 0.25 mm; 21 turns of triple-insulated litz wire | 17 to 20 W | [transformer.md](transformer.md) |
| Battery-stage series inductor, 52 µH | 3 | Ferrite E 65/32/27, N87, 2.5 mm gap | 12 turns of the same litz wire | 6 to 14 W | [series-inductor.md](series-inductor.md) |
| Solar boost inductor, 0.8 mH, 18 A | 2 | Amorphous cut core AMCC-63 | 60 turns of litz wire, 100 strands of 0.3 mm | 16 to 22 W | [boost-inductor.md](boost-inductor.md) |
| Output filter inductor, 0.35 mH, 55 A | 2 | Amorphous cut core AMCC-125 | 44 turns of flat wire 5.6 × 4.0 mm | 37 W | [filter-inductor.md](filter-inductor.md) |

The full calculation tables are in [results.md](results.md).

Not designed here:

- The 63 A interference-filter choke at the grid terminals. Its value depends on the filter as a whole and on emission measurements of a working unit, so it stays a bought part chosen at that stage.
- The three 10 µH inductors on the control board, which are bought parts already on that board's parts list.

## Why these choices

**Transformer.** The core is the largest common E shape, sold by several makers in the same size. Five foil turns on the battery side keep the core flux at 0.22 T with a full battery (117 V); the ferrite saturates near 0.32 T. The foil sits between two halves of the rail winding, which roughly halves the extra heating that 50 kHz current causes in thick copper. The rail winding uses litz wire with three layers of insulation, so the wire itself is the safety barrier between the battery side and the rail side and no margin tape is needed. A 0.05 mm spacer in every leg sets the magnetising inductance at 90 µH. The 6.5 A of magnetising current this draws helps the battery-side switches turn on without loss at light load.

**Series inductor.** It carries the full 50 kHz current, so its core flux swings the whole way every cycle and only ferrite is cool enough. It uses the same core size and coil former as the transformer, bought with a standard 2.5 mm gap in the centre leg, and the same litz wire. The transformer's own leakage (about 1.5 µH) is counted in: 51.8 µH in the inductor gives 53.3 µH for the stage.

**Boost and filter inductors.** These carry a large steady or 50 Hz current with a small 20 kHz ripple on top. An amorphous metal cut core holds 1.3 T before its inductance falls, four times what ferrite holds, so it needs far fewer turns and far less copper. Powder-core rings were tried on paper first and rejected: holding 0.8 mH at 28 A or 0.35 mH at 90 A needs so many turns that the wire resistance comes out two to three times over the budget.

A cut core has one gap in each leg, under the coils, and the magnetic field that spreads out of a gap heats any thick copper next to it. `results.md` shows the size of this: a boost inductor wound with solid 3 mm wire would lose about 15 W in the wire near the gaps, against about 1 W with litz wire. So the boost inductor is wound with litz wire. The filter inductor needs 22 mm² of copper, which does not fit as litz, so it uses flat wire with a spacer under it and a band left clear of copper over each gap.

## Effect on the rest of the design

The simulations used guessed figures for these parts. They now use the designed ones (`sim/thermal/losses.py`, `sim/battery-stage/dab.cir.tmpl`), and both have been run again.

| | Before | With the designed parts |
|---|---|---|
| Heat at 12 kW from the battery (battery at 100 V) | 574 W | 598 W |
| Efficiency at 12 kW (battery at 100 V) | 95.4% | 95.3% |
| Draw with the output on and nothing connected | 61 W | 94 W |
| Continuous power, clean filter, 50 °C room | 12.0 kW | 12.0 kW |
| Continuous power, filter half blocked, 45 °C room | 11.8 kW | 11.7 kW |
| Continuous power, both fans stopped, 25 °C room | 7.3 kW | 5.8 kW |
| Part with the least temperature margin | Transformers | Filter inductors (13 K to spare at 50 °C) |
| Battery-stage currents at 4.3 kW | 61.2 A RMS at 80 V | 60.9 A RMS at 80 V |

Two things changed for the worse and are worth knowing:

- **Idle draw.** The filter inductors lose about 15 W each from the switching ripple whenever the output is on, loaded or not. The earlier estimate allowed 5 W each and did not count it at no load. About half of the 15 W is the estimate of heating in the wire near the gaps, which is the least certain figure in this folder and is deliberately on the high side.
- **The filter inductors now set the limit** when the airflow is poor. They already have temperature sensors (the AC board reads two).

## Materials for one unit

Lengths include about 10% spare and the leads.

| Material | Used in | Quantity |
|---|---|---|
| Ferrite core half E 65/32/27, N87 or N97, no gap (TDK B66387G0000X187 or an equal part in PC40 or PC95 material) | Transformers, inductors | 9 |
| Ferrite core half E 65/32/27, N87, centre leg ground back 2.5 mm (TDK B66387G2500X187, or ground to give 360 nH per turn squared with a plain half) | Series inductors | 3 |
| Coil former for E 65/32/27, one section, rated 155 °C or more (TDK B66388 type), with its clamps or steel band | Transformers, inductors | 6 |
| Litz wire, 420 strands of 0.1 mm, triple insulated (reinforced insulation, 1000 V, 155 °C), about 3.15 mm over the insulation | Transformers, series inductors | 20 m |
| Copper foil 38 × 0.25 mm, soft | Transformers | 2.5 m |
| Tinned copper strip 15 × 1.5 mm for the foil ends | Transformers | 1 m |
| Amorphous cut core AMCC-63 (iron-based alloy 2605SA1 or equal), pair of halves | Boost inductors | 2 pairs |
| Coil former for AMCC-63 | Boost inductors | 4 |
| Litz wire, 100 strands of 0.3 mm, wrapped, no more than 3.9 mm over the wrap, 155 °C | Boost inductors | 20 m |
| Amorphous cut core AMCC-125, pair of halves | Filter inductors | 2 pairs |
| Coil former for AMCC-125 | Filter inductors | 4 |
| Enamelled flat copper wire 5.6 × 4.0 mm, grade 2, 180 °C | Filter inductors | 17 m (3.3 kg) |
| Polyimide film 0.05 mm, no adhesive | Transformer spacers | A4 sheet |
| Glass-epoxy sheet 0.2, 0.5 and 1.0 mm | Gap spacers for the cut cores | 100 × 100 mm of each |
| Aramid paper 0.5 mm (Nomex 410 or equal) | Spacers under windings | 0.2 m² |
| Polyester or polyimide tape 0.06 mm, 40 mm and 19 mm wide | All | 1 roll of each |
| Stainless steel band with buckle, or glass-fibre banding tape | Cut cores | 4 |
| Insulating varnish, 155 °C or better | All | 0.5 litre |
| 10 kΩ temperature sensor on a lead | Transformers, filter inductors | 5 (already in the parts list) |

## Tests

On every part, before it goes into a unit:

| Part | Inductance | Resistance at 20 °C | Insulation | Other |
|---|---|---|---|---|
| Transformer | 72 to 108 µH on the foil winding at 10 kHz | Foil 1.2 mΩ, litz 15 mΩ | 3 kV AC for 60 s between windings; 1.5 kV each winding to core | Ratio 4.20 ± 1%; leakage 1 to 3 µH measured on the litz winding with the foil shorted |
| Series inductor | 48 to 55 µH at 10 kHz | 9.4 mΩ | 1.5 kV AC winding to core | |
| Boost inductor | 0.76 to 0.84 mH at 1 kHz | 20 mΩ | 2.5 kV AC winding to core | |
| Filter inductor | 0.33 to 0.37 mH at 1 kHz | 5.6 mΩ | 2.5 kV AC winding to core | |

Use a four-wire meter for the resistances. Take the limits as plus or minus 10% of the figure given.

On the first part of each kind, in addition:

- **Inductance at full current.** Charge a capacitor bank, switch it across the inductor and watch the current ramp on an oscilloscope. The ramp must stay straight to 30 A (series inductor), 28 A (boost) and 90 A (filter). A ramp that bends upward shows saturation.
- **Temperature.** Run the part in the unit at full power until its temperature settles, with a thermocouple taped to the winding surface and one on the core. Limits: 115 °C on the transformer and series inductor, 120 °C on the cut-core inductors. Then touch-test or scan the copper nearest each gap of the cut cores: a hot band there means the gap heating is worse than estimated.
- **Idle draw.** With the output on and no load, measure what the unit takes from the battery and how warm the filter inductors get in an hour. This checks the least certain estimate here.
- **Noise.** Amorphous cores can hum at twice the mains frequency. If the filter inductors are audible, band them tighter and varnish them again.

The insulation test voltages are engineering choices for a personal build. Take them from IEC 62109-1 before any product is sold.

## How sure the figures are

| Figure | Basis | Confidence |
|---|---|---|
| Core flux, saturation margins, turns | Core datasheets and the circuit's voltages | Good |
| Ferrite core heat | Datasheet typical loss at 100 °C. The guaranteed maximum is about 1.4 times higher, and the loss is higher when cold | Fair |
| Copper heat in the transformer | One-dimensional field method with the current's harmonics | Fair; expect ± 25% |
| Transformer leakage inductance | Field energy between the windings | Rough; measure it |
| Amorphous core heat | Maker's loss formula, which the core drawing's test point confirms | Fair |
| Heat in the core faces at the gaps | An empirical formula made for steel laminations at low frequency | Rough; could be half or double |
| Heat in the wire near the gaps | Field of a gap taken as that of a line current, each wire treated alone | Rough and on the high side; could be half |
| Temperature rise | Rule-of-thumb thermal resistance by core volume or surface area | Rough; the first-part test decides |
| Gap spacer thickness of the cut cores | Formula for the spreading flux | Starting point only; set by measurement |

Other limits:

- The dimensions of the AMCC-63 and AMCC-125 cores are the standard ones for those sizes as recalled, checked against a published table of the matching coil formers. They are not copied from the maker's own table. Check the core and former drawings from the supplier before ordering wire.
- The E 65 coil former datasheet gives a mean turn length of 188 mm, which does not agree with its own drawing (about 138 mm). The calculations use the drawing.
- The parts are not placed in the case yet, because the case is not designed. Keep steel at least 10 mm from the gaps of the cut cores.
- Prices in the parts list assume cores from a Chinese maker. They are estimates, not quotes.

## Regenerating

```bash
python3 design.py
```

writes `results.md` and `drawings/`. It needs numpy, scipy and matplotlib. Before it calculates anything it checks its loss formulas against cases with known answers, and its battery-stage waveform against the circuit simulation, and stops if one is off. The chosen turns, wire and gaps are constants near the top of each part's section in the script. After a change that alters a resistance or a loss, copy the figures from section 6 of `results.md` into `sim/thermal/losses.py` and run the temperature study again.

## Sources

- TDK Electronics, ferrite core data sheet E 65/32/27 (B66387) with its coil former: https://www.tdk-electronics.tdk.com/inf/80/db/fer/e_65_32_27.pdf
- TDK Electronics, ferrite material data sheet N87: https://www.tdk-electronics.tdk.com/download/528882/71e02c7b9384de1331b3f625ce4b2123/pdf-n87.pdf
- Hitachi Metals, drawing of the AMCC-4 amorphous cut core (dimension convention, stacking factor, loss test point): https://www.hilltech.com/pdf/amor_cores/AMCC4,%20rev.07.pdf
- Dexter Magnetic Technologies, coil formers for AMCC cores (former dimensions): https://www.dextermag.com/wp-content/uploads/2017/09/Dexter_Miles-Platts_AMCC_Bobbins.pdf
- Rubadue Wire, litz wire diameters: https://www.rubadue.com/knowledge-base/a-brief-explanation-of-litz-diameters-and-tolerance
- C. W. T. McLyman, *Transformer and Inductor Design Handbook*: spreading-flux factor, gap loss, temperature rise from surface area.
- P. L. Dowell, "Effects of eddy currents in transformer windings", Proc. IEE, 1966; J. P. Vandelac and P. D. Ziogas, IEEE Trans. Power Electronics, 1988: copper loss in layers.
- K. Venkatachalam, C. R. Sullivan, T. Abdallah and H. Tacca, "Accurate prediction of ferrite core loss with nonsinusoidal waveforms using only Steinmetz parameters", IEEE COMPEL, 2002: core loss for the real waveforms.
