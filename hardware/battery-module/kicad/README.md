# Battery module board: schematic

Revision 0.2 of the circuit for the board that bolts onto one 8-cell module. It takes in the changes from four design reviews (see `docs/review/findings.md`). It has not been built or tested.

Open `battery-module.pdf` to read the circuit without installing anything. Open `battery-module.kicad_pro` in KiCad 9 to edit it.

## What the board does

| Block on the drawing | Job |
|---|---|
| 1. Cell connections | One keyed 10-way plug brings in ten leads from the studs. For each cell: a balancing switch with an 8 Ω load (about 0.4 A) and a filter in front of the monitor chip. |
| 2. Monitor chip | TI BQ7695202. Measures the eight cells and three temperatures, runs balancing, and trips on its own limits without the processor. |
| 3. Board supply | Feeds the chip from the top of the module. The chip makes 3.3 V for the rest of the board. |
| 4. Temperature sensors | Three 10 kΩ sensors on leads, each with a series resistor and a small capacitor. |
| 5. Chip to processor | Data-bus pull-ups and the chip's reset line. |
| 6. Permit loops | Two isolated switches, one in the charge-permit loop and one in the discharge-permit loop. Each stays closed only while the chip reports no fault of that kind and the processor keeps toggling its "alive" signal. |
| 7. Processor | STM32G0B1 in the 48-pin package, with an 8 MHz crystal. Reads the chip, reports over the data cable, drives the lights. |
| 8. Lights | Healthy and fault lights and a four-step charge gauge. |
| 9. Isolated data link | Isolated CAN with reinforced insulation, surge protection, and the two 8-way data connectors (in and out). |
| 10. Button, wake, address | A button that wakes the board and shows the gauge, a wake signal from the data cable, and two solder links that set the module number. |

The battery current never passes through this board. The link bars carry it; the board only measures.

## What changed from revision 0.1

| Change | Reason (finding) |
|---|---|
| Sense leads come through one plug, J10, with a fuse at the stud end of every lead. The pads, on-board fuses, reversed-cell lights and clamp diodes are gone | A reversed or mis-landed lead could overstress the chip and heat the balancing parts. The harness is now checked with a separate test plug before it is fitted (B1, B4, B5, B31, B32) |
| One negative lead. The chip's lowest input goes to board ground through its input resistor | The datasheet's condition for connecting leads in any order; removes the fused ground return (B6, B7, B38) |
| Balancing transistors are PNP, with a base resistor and a protection diode | A FET had too little gate drive at this cell's voltage (B18, B28, B29) |
| Two permit loops, each driven by a logic gate and a solid-state relay, with an "alive" pump from the processor | One loop made a full or cold battery cut off the house; stuck-high faults went undetected (B2, B9, B15, B34) |
| 8-way data cable; termination and loop closure move to an end plug | The loops could not close at the last module (B30) |
| Wake path into the chip's TS2 pin from the button and from the data cable's 5 V | The chip could not be woken from shutdown (B11) |
| 48-pin processor with a crystal; button moved to PB5; pull-down on the programming clock; reset on the header | The 32-pin package has no crystal pins, and CAN needs an accurate clock (B17, B23) |
| ISO1042DWV isolated CAN part, 8 mm solid-state relays and optocoupler | The earlier part had basic insulation only (B16) |
| Surge protection and bulk capacitor on the data cable side | (B22) |
| Larger supply resistor and capacitors; exact diode part named; series resistor on the header's 3.3 V pin | (B21, B35, B36, B37) |
| 2.2 nF on each temperature input, not 100 nF | The chip's datasheet limits this capacitor to under 4 nF (B25) |

## Files

| File | Purpose |
|---|---|
| `battery-module.kicad_sch` | The schematic |
| `battery-module.pdf` | The schematic as a PDF |
| `battery-module.kicad_sym` | Symbols for the monitor chip and the isolated CAN part, which KiCad's library does not include |
| `make_schematic.py` | Script that writes the schematic, the symbols and `intended-netlist.json` |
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
- Every pin is on the net the script intended (100 nets, 134 parts).
- Monitor chip pin numbers, unused-pin handling and the 8-cell input arrangement follow the TI datasheet (SLUSE13B).
- Isolated CAN pin numbers follow the TI datasheet (SLLSF09). Its transmit and receive pins are the other way round from the part used in revision 0.1.
- Processor pin numbers come from KiCad's library for the 48-pin part.

These checks show the drawing is consistent. They do not show the circuit is right.

## How the main circuits work

- **Balancing.** The chip's own balancing switch pulls about 18 mA through the 100 Ω input resistor and the 47 Ω base resistor. About 8 mA of that is base current for the PNP transistor, which carries the 0.4 A through the 8 Ω load. The diode across the base protects it when the pack voltage jumps.
- **Permit loops.** The chip's two fault outputs are set to be high when healthy. Each goes to a logic gate together with ALIVE, a voltage that exists only while the processor toggles a pin. The gate drives a solid-state relay whose contact is in series with the same contact on the other modules. The main board passes a small current round each loop and checks that it sees the end plug's 1 kΩ: more means a loop is open, less means it is shorted.
- **Wake.** In shutdown the chip switches off its 3.3 V output, so the processor is off too. Pulling the TS2 pin low wakes it. The button does this by hand; the optocoupler does it whenever the main board powers the data cable.
- **Harness.** Each lead has a ring terminal and a fuse close to the ring, and is cut to reach only its own stud. The supply lead (pin 10) is separate from the top sense lead so that the board's supply current does not pass through a sense fuse.

## Chip settings

The chip's protection works only once it is configured. In production the settings are programmed into each chip on a fixture before the board is fitted; on prototypes the processor writes them. In both cases the processor reads them back at every start and keeps both loops open if they are wrong.

- Cell map 0x807F: cells on inputs 1 to 7 and 16.
- Over-voltage, under-voltage and temperature limits for this cell. The chip's default over-voltage limit is about 4.35 V, which is far too high.
- DCHG and DDSG enabled as fault outputs, high when healthy, driven at the 3.3 V level.
- TS1, TS3 and HDQ as temperature inputs; TS2 as wake only.
- Open-wire check on. Charge pump off.
- Neighbouring cells never balanced together; at most four cells at once.
- The processor uses the bus checksum that this chip version expects.

## To verify before ordering boards

1. On a bench supply and a resistor ladder: the fault outputs in reset, in shutdown and in each fault, and both loops opening with the processor held in reset.
2. Balancing current and transistor temperature at 3.4 V and 3.65 V per cell, with the chip's internal switch at both ends of its resistance range.
3. Wake from shutdown by the button and by the data cable's 5 V, and that holding TS2 low in normal running does no harm.
4. Heat from the balancing resistors: four cells can balance at once, about 6.7 W on the board. Measure under the cover, and check the temperature sensors are not warmed by it.
5. How the PACK and LD pins should be tied when the chip is not driving its own disconnect transistors. They are tied to the top of the module through 10 kΩ and to ground.
6. Clearances: 8 mm between the battery side and the data-cable side of U3, U4, U7 and U8.
7. The test plug for the harness is not designed yet: eight two-colour lights and a supply-polarity light on a mating connector.
8. Footprints are assigned but none has been checked against the real part.
