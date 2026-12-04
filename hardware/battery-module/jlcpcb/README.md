# Battery module board: files for JLCPCB

Everything JLCPCB needs to make and assemble the 8-cell battery module board, revision 0.2.

**Status: a first prototype layout, checked by software only.** No person has reviewed the board layout and nothing has been built. Order a handful of prototypes (5 boards, 2 assembled is typical), not a production batch. The main unit cannot be ordered yet: it has no schematic.

## What is in this folder

| File | What it is | Where it goes on JLCPCB |
|---|---|---|
| `battery-module-gerbers.zip` | Copper, solder mask, paste, silkscreen, outline and drill files | "Add gerber file" on the order page |
| `bom-jlcpcb.csv` | Parts for machine assembly: 124 parts of 40 kinds | "Add BOM File" in the assembly step |
| `cpl-jlcpcb.csv` | Position and rotation of each of those parts | "Add CPL File" in the assembly step |
| `parts-to-fit-by-hand.csv` | Eight through-hole parts that are soldered by hand | Not uploaded |
| `board-top.png`, `board-bottom.png` | Pictures of the board | For reference |

## The board

- 150 × 100 mm, two copper layers, 1.6 mm thick. All machine-placed parts are on the top.
- Four 3.2 mm mounting holes, 4 mm in from each corner. Use plastic standoffs.
- The cell leads arrive through one 10-way plug on the left. The two data connectors are on the right.
- A strip 7.6 mm wide with no copper on either layer separates the data-cable side from the cell side. Every part that crosses it has at least 8 mm between its two sides.
- The sixteen balancing resistors are along the top edge, 30 mm from the monitor chip.

This replaces the earlier idea of a 576 mm board lying along the top of the cells. Since revision 0.2 the cell leads come through a harness plug, so the board no longer has to reach every cell. A small board is cheaper, fits a standard panel and does not flex with the cells. It mounts on the module's end plate or beside the cells under the cover. **This is a change of mechanical concept and needs the owner's agreement.**

## What has been checked

| Check | Result |
|---|---|
| Schematic electrical rules check (KiCad) | 0 errors, 0 warnings |
| Schematic against the intended connection list | 100 nets, all match |
| Board against schematic (KiCad parity check) | 0 differences |
| Board design rules (KiCad): spacing, track width, holes, edges, unconnected pins | 0 violations, 0 unconnected |
| Isolation rule: 8 mm between data-cable side and cell side | Passes. The same check fails when tightened to 8.5 mm, which proves it is active |
| Part numbers | 37 of 40 kinds have an LCSC number that was read back from the LCSC catalogue on 2026-12-04 and matched |

## What has not been checked

- **Nobody has reviewed the layout.** Tracks were placed by a simple automatic router written for this board (`../pcb/route_pcb.py`). It passes the design rules, but a person should look at it before money is spent. Points to look at: capacitors close to the chip pins they serve, the crystal tracks, and the paths that carry balancing current.
- **Heat from the balancing resistors.** Each can dissipate 0.83 W, and up to eight run at once. The copper around them is modest. Measure their temperature on the first board.
- **Part rotation.** JLCPCB turns some packages differently from KiCad. The usual corrections are applied, but every chip, diode, transistor and light must be checked in JLCPCB's placement preview before paying. The dot or bar on the part must match the mark on the board.
- **Stock.** Five kinds were out of stock or low when checked. They are marked in the parts list.
- **Three kinds have no number**: the 5 V surge diode (SMAJ5.0A), the 220 Ω 1 W resistor and the push button. Pick them in JLCPCB's part search during upload. The button footprint is for the E-Switch TL3342; another button needs a footprint check.
- **Crystal.** The crystal listed needs 12 pF of load. The schematic's 12 pF capacitors suit it roughly; 18 pF would be more accurate.
- The bench checks listed in `../kicad/README.md`.

## How to order

1. Go to jlcpcb.com and choose "Order now". Upload `battery-module-gerbers.zip`.
2. The site should read the size as 150 × 100 mm and 2 layers. Leave thickness at 1.6 mm and copper at 1 oz. Choose a lead-free finish. Set "Mark on PCB" to remove the order number, or let JLCPCB choose where it goes.
3. Turn on "PCB Assembly". Choose the top side and how many boards to assemble.
4. Upload `bom-jlcpcb.csv` and `cpl-jlcpcb.csv`.
5. On the parts page, pick parts for the three lines with no number and replace any that are out of stock.
6. On the placement page, check the rotation of every polarised part: U1 to U7, Y1, Q1, Q110 to Q180, and every part whose name starts with D.
7. Order. The price appears on the site once the files are in.

When the boards arrive:

1. Solder the eight parts in `parts-to-fit-by-hand.csv`.
2. Program the monitor chip's settings and the processor before connecting any cells.
3. Do the bench checks in `../kicad/README.md` on a current-limited supply.
4. Only after the board passes, coat it. Keep the coating off the connectors, the button and the programming header.

## How to regenerate

```bash
cd ../pcb
```

```bash
python3 make_pcb.py
```

```bash
python3 route_pcb.py
```

```bash
python3 make_jlcpcb.py
```

Needs KiCad 9 with its Python module and footprint libraries, plus numpy and numba.
