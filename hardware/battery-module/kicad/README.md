# Battery module board: schematic

First-pass circuit for the board that bolts onto one 8-cell module. It has not been reviewed by a second engineer, built or tested.

Open `battery-module.pdf` to read the circuit without installing anything. Open `battery-module.kicad_pro` in KiCad 9 to edit it.

## What the board does

| Block on the drawing | Job |
|---|---|
| 1. Cell connections | Nine fused sense leads from the link bars. For each cell: a red light that comes on if the cell is fitted backwards, a balancing switch with an 8 Ω load (about 0.4 A), and a filter and clamp in front of the monitor chip. |
| 2. Monitor chip | TI BQ7695202. Measures the eight cells and three temperatures, runs balancing, and trips on its own limits without the processor. |
| 3. Board supply | Feeds the chip from the top of the module. The chip makes 3.3 V for the rest of the board. |
| 4. Temperature sensors | Three 10 kΩ sensors on leads. |
| 6. Safety loop | An isolated switch that stays closed only while the chip reports no charge fault, no discharge fault, and the processor is alive. |
| 7. Processor | STM32G0B1. Reads the chip, reports over the data cable, drives the lights. |
| 8. Lights, button, address | Healthy and fault lights, a four-step charge gauge, a button to show it, and two solder links that set the module number. |
| 9. Isolated data link | Isolated CAN and the two 6-way data connectors (in and out). |

The battery current never passes through this board. The link bars carry it; the board only measures.

## Files

| File | Purpose |
|---|---|
| `battery-module.kicad_sch` | The schematic |
| `battery-module.pdf` | The schematic as a PDF |
| `battery-module.kicad_sym` | Symbol for the monitor chip, which KiCad's library does not include |
| `make_schematic.py` | Script that writes the schematic, the symbol and `intended-netlist.json` |
| `kicadlib.py` | Helper that copies symbols out of the KiCad libraries |
| `check_netlist.py` | Compares what KiCad reads from the drawing with what the script intended |

The schematic is generated, so that the eight identical cell circuits cannot drift apart. To change it, edit `make_schematic.py` and run:

```bash
python3 make_schematic.py
```

```bash
python3 check_netlist.py
```

```bash
kicad-cli sch erc --severity-all battery-module.kicad_sch
```

Once the circuit settles and board layout starts, edit the schematic in KiCad directly and retire the script.

## Checks done so far

- KiCad electrical rules check: 0 errors, 0 warnings.
- Every pin is on the net the script intended (98 nets, 141 parts).
- Monitor chip pin numbers, unused-pin handling and the 8-cell input arrangement follow the TI datasheet (SLUSE13B).

These checks show the drawing is consistent. They do not show the circuit is right.

## Decisions that came from the chip's datasheet

- **Balancing needs an extra transistor per cell.** The chip's built-in balancing switch is limited to 0.1 A. Here it only pulls about 15 mA through the 100 Ω input resistor, and the voltage across that resistor turns on a P-channel transistor that carries the 0.4 A.
- **Reversed-cell protection needs a clamp diode per cell.** The chip tolerates only 0.3 V of reverse voltage between neighbouring inputs. A Schottky diode after the input resistors holds a reversed cell to about that level, with the current limited to roughly 15 mA.
- **The board has its own supply leads.** If the processor's supply current flowed through the top and bottom sense leads, those two cells would read a few millivolts wrong.
- **The chip must be the BQ7695202 version.** It powers up with its 3.3 V output on. The plain BQ76952 keeps it off until told otherwise, and the processor that would tell it runs from that output.

## To verify before ordering boards

1. The balancing transistor must switch on fully with about 1.3 V on its gate. The candidate (Toshiba SSM3J328R) is specified at 1.5 V, so this needs a bench test or a better part.
2. The clamp diode is a trade-off: a lower-voltage diode protects better but leaks more and disturbs the cell reading. Test a reversed cell on the bench with a BAT54-class diode and measure the voltage at the chip.
3. Polarity of the chip's two fault outputs (DCHG and DDSG), from the TI technical reference manual. The safety loop assumes high means healthy.
4. How the PACK and LD pins should be tied when the chip is not driving its own disconnect transistors. They are tied to the top of the module through 10 kΩ and to ground.
5. Heat from the balancing resistors: four cells can balance at once, about 5.5 W on the board.
6. The programming header sits at battery potential. Use an isolated programmer, or a laptop running on its own battery.
7. Footprints are assigned but none has been checked against the real part.
