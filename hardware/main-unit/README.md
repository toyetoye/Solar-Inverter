# Main unit: the five boards

The inverter's main unit is built from five board designs. One of them, the battery stage, is ordered three times. Each has its own folder with a schematic, a board layout, a PDF of the schematic and a `jlcpcb/` folder holding the files JLCPCB needs.

**Status: first prototype layouts, checked by software only.** No person has reviewed these layouts and nothing has been built. The tracks were placed by a router written for this project (`../common/pcblib.py`). Order a handful of prototypes, not a production batch, and have an experienced power-electronics engineer look at the layouts before any board is connected to a battery, a solar string or the mains.

## The boards

| Folder | Board | Size (mm) | Copper | Fitted by JLCPCB | Fitted by hand | Order |
|---|---|---|---|---|---|---|
| `stage/` | Battery stage: 4.3 kW between the battery and the rail, through a transformer | 245 × 115 | 4 layers, 2 oz outside, 1 oz inside | 99 parts, 21 kinds | 46 | 3 per unit |
| `rail/` | Rail capacitors, rail bleed and the two solar boost stages | 262 × 190 | 4 layers, 2 oz outside, 1 oz inside | 78 parts, 16 kinds | 50 | 1 |
| `bridge/` | Output bridge: ten transistors, their drivers and gate supplies | 200 × 125 | 4 layers, 2 oz outside, 1 oz inside | 91 parts, 13 kinds | 27 | 1 |
| `ac/` | AC board: filter capacitors, three switched outputs, current and voltage measuring, insulation test, relay drivers | 240 × 172 | 4 layers, 2 oz outside, 1 oz inside | 132 parts, 20 kinds | 44 | 1 |
| `control/` | Control board: two processors, supplies, hardware trips, links to every other board and to the display | 228 × 150 | 4 layers, 1 oz | 378 parts, 42 kinds | 28 | 1 |

All machine-placed parts are on the top of each board. The power transistors of the stage, rail and bridge boards stand in a row along one edge with their tabs flush with it, so each board bolts to a heatsink along that edge. The tabs are live: use insulating pads.

Why five boards and not one: a single board for 12 kW would be about 400 × 350 mm, beyond what JLCPCB assembles at its standard price, and one fault would scrap all of it. Separate boards can also be built and proved one at a time, at low voltage first. **This is a change from the single "main board" in the earlier parts list.**

## What is live

| Area | Joined to | Treat as |
|---|---|---|
| Battery side: left part of each stage board, left part of the control board | Battery negative. Up to 117 V DC | Dangerous |
| Rail side: right part of each stage board, all of the rail and bridge boards, the AC board, the right part of the control board | Rail negative. Up to 520 V DC, and joined to the mains through the output bridge | Live |
| Display corner of the control board (J60 and half of U52) | Nothing else. 5 V from the display | The only part a user may touch |
| Earth terminal of the AC board (J26) | Protective earth | Earth |

Spacing built into the layouts and enforced by KiCad's rule check:

- 8 mm of bare board, on every layer, between any two of these areas. Only isolator chips, the transformer and isolated supplies cross.
- On the rail side, 2.5 mm between copper of different voltage groups (1.3 mm where one of them is a surface-mount pad).
- On the battery side, 1.0 mm between voltage groups (0.5 mm at a surface-mount pad).

These figures are engineering choices that still have to be checked against IEC 62109-1 and IEC 60664-1 for the pollution degree and altitude of the installation.

## How the boards connect

Ribbons carry signals and small supplies. They must be no longer than 200 mm. Every pin has been compared, board against board, by script.

| Ribbon | From | To | Carries |
|---|---|---|---|
| 16-way × 3 | Control J11, J12, J13 | Stage 1, 2, 3 J1 | 12 V gate supply, four drive signals, enable, 3.3 V, current, two temperatures |
| 20-way | Control J50 | Rail J1 | 15 V gate supply, two solar drive signals, bleed, driver enable, solar currents and voltages, rail and midpoint voltage, temperature |
| 16-way | Control J51 | Bridge J1 | 15 V gate supply, six drive signals, enable, bridge current, temperature |
| 34-way | Control J52 | AC J1 | Seven relay commands, insulation test, four currents, shunt signal, three voltages, earth voltage, two inductor temperatures |

Two-wire leads:

| Lead | From | To |
|---|---|---|
| 15 V for the rail-side drivers of each stage | Control J53, J54, J55 | Stage J2 |
| 12 V relay supply | Control J42 | AC J2 |
| Relay coils off the board (two grid pairs, neutral-to-earth, start-up bypass) | AC J3 | The grid relay assembly |
| Neutral-to-earth relay monitor contact | AC J4 | The relay's spare contact |
| Rail positive for the insulation test, thin and fused | Rail board | AC J25 |
| Grid and between-relay voltage sense, thin and fused | Grid relay assembly | AC J21 to J24 |

Power connections are bolted lugs with nut and spring washer: M5 for the high-current paths, M4 for the rail side of the stage boards and for the small terminals. The rail board is the hub: its lugs J3 to J10 feed the bridge board and the three stage boards. Bolt the rail board next to the bridge board and keep those two links short and wide.

Control board, other connectors:

| Connector | Purpose |
|---|---|
| J30 | 12 V in from the supply module fed by the battery |
| J40, J41 | 15 V in from the isolated module fed by the battery, and from the start-up module fed by the rail or grid |
| J20 | Cable to the battery modules: 5 V, CAN, charge and discharge permit loops |
| J21 | Pack current shunt (100 µΩ, in the negative lead) |
| J22 | Pack voltage and stage-side voltage, each through a fuse. Up to 130 V on each outer pin; the middle pin is not used |
| J31, J36, J32 | Main contactor coil, pre-charge relay coil, and the pilot contact of the battery plug: pulling the plug drops both |
| J33, J34, J35 | Two fans and the inlet air sensor |
| J56 | Earth-leakage current sensor |
| J39, J49 | Programming headers, one per processor. J49 is live when the unit is powered: program it with the rail discharged and the mains unplugged, or through an isolated programmer |
| J60 | CAN and 5 V to the display |

## Parts that are not on any board

These are wired in by hand and bolted to the case or heatsink. They are in the parts list (`../../bom/`).

- Three transformers and three series inductors, one set per battery stage. The transformer's foil ends bolt to lugs J7 and J8 of the stage board. Its litz winding goes through the series inductor to lugs J11 and J12. Its temperature sensor plugs into J4.
- Two 0.8 mH solar boost inductors and two 0.35 mH output filter inductors.
- These wound parts are designed in `../magnetics/`, with a build sheet and tests for each.
- The 1 kΩ 100 W bleed resistor and the 3.3 Ω 25 W filter damping resistor.
- The four grid relays, the neutral-to-earth relay, the start-up limiter with its bypass relay, the fuses and the surge arresters.
- The battery contactor, pre-charge relay and resistor, battery fuse and the 100 µΩ shunt.
- Three bought supply modules: battery to 12 V, battery to isolated 15 V, rail or grid to 15 V.
- Heatsink, fans, temperature sensors on leads, the display.

## What has been checked

| Check | Stage | Rail | Bridge | AC | Control |
|---|---|---|---|---|---|
| Schematic rules check (KiCad): errors | 0 | 0 | 0 | 0 | 0 |
| Schematic against the intended connection list | 65 nets match | 58 match | 50 match | 114 match | 243 match |
| Board against schematic | 0 differences | 0 | 0 | 0 | 0 |
| Board design rules: spacing, widths, holes, edges, unconnected pins | 0 violations | 0 | 0 | 0 | 0 |
| Spacing rules proved live by placing copper where it must not be (`prove_rules.py`) | 3 of 3 caught | 1 of 1 | 1 of 1 | 2 of 2 | 3 of 3 |
| Kinds of part with an LCSC number read back from the LCSC catalogue | 12 of 21 | 7 of 16 | 9 of 13 | 16 of 20 | 35 of 42 |

The schematic rules check gives a few warnings on the AC and control boards. All say that a symbol differs from the copy in KiCad's library, which is harmless.

## What has not been checked

Read this before spending money.

- **No person has reviewed any layout.** Passing the rule check means nothing shorts and the spacings hold. It does not mean the board works well.
- **Heat in the copper.** The battery side carries up to 70 A per stage and the AC board up to 63 A. Places to measure on the first boards: the path from the current sensor to the capacitors on the stage board, the necks in the bridge board's output strips, the mains paths and the shunt copper on the AC board.
- **Switching behaviour.** Gate tracks, loop areas and the position of decoupling capacitors were not tuned by hand. Look at every gate waveform at low voltage before raising it. The gate track to Q11 on the stage board is long.
- **Control board signal quality.** Crystal tracks are 18 to 21 mm long with two to four vias each. The analogue supply tracks are about 30 mm. The battery-side reset track is 206 mm long. The processors' supply capacitors sit about 15 mm from the chips and act through the planes. Check that both crystals start, that the readings are quiet and that reset is not disturbed by switching.
- **Crystal capacitors.** The 18 pF load capacitors may need changing to suit the crystal chosen.
- **12 V regulator output capacitors** on the control board lose much of their value at 12 V. Check ripple on the bench and add capacitance if needed.
- **Contactor coil current** runs in 0.5 mm tracks on the control board. They suit about 1 A. Check the coil current of the contactor chosen.
- **Hardware trip levels** (pack 130 V and ±255 A, rail 525 V, bridge ±97 A, solar 29 A, AC ±427 V, 5 A of DC in the output) come from resistor values and have not been measured.
- **Insulation between layers** relies on the board material alone. Standards may ask for more between the rail and the battery side on inner layers.
- **Part rotation.** JLCPCB turns some packages differently from KiCad. Check every chip, diode and transistor in JLCPCB's placement preview.
- **Parts without a number.** Each board has some kinds with no LCSC number (list below). They must be chosen in JLCPCB's part search, and the footprint of the part chosen must match.
- **Stock and price** were not checked for the main-unit boards.
- **Compliance.** Nothing here has been tested against IEC 62109, grid codes or EMC limits.

Decisions that changed and need the owner's agreement:

- Five boards instead of one.
- The grid relays, the neutral-to-earth relay, the fuses, surge arresters and start-up limiter are mounted off the AC board.
- The output relays are 33 A parts (ALFG2PF12) behind fuses of 16, 20 and 32 A.
- The output filter capacitor is 2 × 4.7 µF (9.4 µF) instead of 2 × 5 µF.
- Gate supplies of the output bridge are bought isolated modules (Murata MGJ2).
- The small supplies are bought modules, not designed here.

## Parts without an LCSC number

| Board | Choose in JLCPCB's part search |
|---|---|
| Stage | 100 nF 1 kV capacitor ×2, 1 µF 250 V ×4, 15 V zener ×4, ES1J diode ×4, 18 V zener ×4, 4.7 Ω ×8, 100 kΩ high-voltage ×3, IRS21867S ×2, UCC21520DW ×2 |
| Rail | 100 nF 1 kV ×2, 18 V zener ×3, 800 V 2 A transistor, 150 kΩ ×12, 330 kΩ ×20, 47 Ω, 2 mΩ 3 W shunt ×2, UCC27524D ×2, INA181A2 ×2 |
| Bridge | 100 nF 1 kV ×4, SMAJ18CA ×10, 6.8 Ω ×10, UCC21520DW ×3 |
| AC | 800 V 2 A transistor, 2 mΩ 3 W shunt ×2, 330 kΩ ×36, AMC3301 |
| Control | SMAJ5.0A, 0.5 A resettable fuse (1812), 10 µH 3 A inductor ×3, STM32G474RET6 ×2, INA181A2, ISO7721FDWV ×2, ISO1042DWV |

The 150 kΩ, 330 kΩ and 100 kΩ resistors stand in strings across hundreds of volts. Choose parts rated for at least 200 V each (1206 size, "high voltage" or "anti-surge" types).

## How to order

The steps are the same for each board. `NAME` is the folder name.

1. Go to jlcpcb.com and choose "Order now". Upload `NAME/jlcpcb/NAME-gerbers.zip`.
2. Check that the site reads the size in the table above and 4 layers. Thickness 1.6 mm. Lead-free finish.
3. Copper: for the stage, rail, bridge and AC boards choose 2 oz outer copper and 1 oz inner copper. For the control board choose 1 oz. If the site refuses 2 oz for one of the boards, stop and ask: the wide copper areas were sized for 2 oz.
4. Choose a board material with a tracking index (CTI) of 600 V if the site offers it for the four boards that carry the rail.
5. Turn on "PCB Assembly", top side. Upload `bom-jlcpcb.csv` and `cpl-jlcpcb.csv` from the same folder. Boards wider than JLCPCB's economy limit need the "Standard" assembly service; the site says so.
6. On the parts page, choose parts for the lines with no number and replace any that are out of stock.
7. On the placement page, check the rotation of every polarised part.
8. Order. The price appears on the site once the files are in. Order three or more stage boards.

When the boards arrive, solder the parts in `parts-to-fit-by-hand.csv` (power transistors, large capacitors, lugs, connectors, relays, sensors). Fit the power transistors last, with the board on its heatsink, so their leads are not stressed.

Bring-up order: control board alone on a bench supply, then one stage board at 24 V with a current limit, then the rest one at a time. Prove each hardware trip before raising any voltage.

## How to regenerate

In each board's folder:

```bash
python3 make_schematic.py
```

```bash
python3 make_pcb.py
```

```bash
python3 prove_rules.py
```

```bash
python3 make_jlcpcb.py
```

Needs KiCad 9 with its Python module and libraries, plus numpy, numba and matplotlib. The control board takes about five minutes to route. The other four were routed before the router's last changes; running `make_pcb.py` on them again may give a different, still rule-checked, result.

Shared code is in `../common/`: `schlib.py` draws schematics, `pcblib.py` places and routes, `prove_rules.py` tests the spacing rules, `jlcpcb.py` writes the ordering files, and `main-unit.kicad_sym` and `main-unit.pretty` hold the symbols and footprints that KiCad's own libraries lack.
