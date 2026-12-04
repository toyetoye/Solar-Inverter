# Design summary

This records the design decisions made so far. Costs and part choices are in `bom/`.

## Ratings

| Item | Value |
|---|---|
| Output | 230 V single-phase, 12 kW when cool, about 10 kW in high heat |
| Battery | 32 EVE LF280K cells in series, 80 to 117 V, 28.7 kWh |
| Solar | 2 tracked inputs, 500 V maximum open-circuit, about 18 A each |
| Internal rail | 380 to 470 V when working, following the battery voltage; 500 V maximum |
| Grid input | 63 A, with a software-set current limit |

## Power stages

- **Battery stage.** Three identical two-way isolated stages of 4 kW each (dual active bridge). The transformer isolates the battery from the mains side. Software sheds stages at light load.
- **Rail voltage.** The rail target is a software setting: 4.2 times the battery voltage, kept between 380 and 470 V, and never below what the grid peak or the solar strings need. This cuts wasted current in the battery stage (see `sim/battery-stage/README.md`).
- **Solar stage.** One boost stage per string, feeding the rail.
- **Output stage.** Three legs rated 2.5, 3.5 and 6 kW, in step with each other, sharing one neutral leg that switches at 50 Hz. Each leg is a separately controlled 230 V output.
- **Grid connection.** Two series relays connect the grid to the 6 kW output. While the grid is present, that leg runs backwards as the charger and feeds the rail.

## Load shedding

Each output leg is switched off by software at a set battery level, with no output relays.

| Output | Rating | Typical loads | Example shed level |
|---|---|---|---|
| 1 | 2.5 kW | Lights, router, phone charging | 10% |
| 2 | 3.5 kW | Fridge, freezer, sockets | 30% |
| 3 | 6 kW | Air conditioners; also the grid connection | 80%, or only on grid or surplus solar |

A leg that has stopped switching is not isolated. Each output has a fuse, and each circuit keeps its own breaker.

## Battery

- Four identical 8-cell modules, about 26 V each, so a single module is safe to touch.
- The cells have welded M6 studs. Link bars, sense leads and the board's supply leads go over the studs under a flange nut. Details are in "Cell terminals" below.
- Each module has a bolt-on board carrying the link bars, sense fuses, cell-monitor chip, balancing, temperature sensors and indicators. The first-pass schematic is in `hardware/battery-module/kicad/`.
- Modules connect with keyed power jumpers and a 6-wire data cable carrying isolated CAN and a hardware safety loop.
- The cell-monitor chip is the independent protection layer: it can open the safety loop without the main controller.
- The inverter's battery stage acts as the battery disconnect. There is no separate bank of disconnect transistors and no pre-charge circuit.

## Cell terminals

Figures from the supplier's drawing and a measured photo of the stud. Check them with calipers on the delivered cells.

| Item | Value |
|---|---|
| Stud | M6, welded, about 10.3 mm of thread |
| Contact collar under the stud | 11.1 mm across, 2.0 mm high |
| Terminal base | 16.0 mm across |
| Terminal spacing on one cell | 123.0 mm |
| Cell thickness, which sets the link spacing | 72.0 mm |
| Top of stud above the cell lid | about 15 mm |
| Tightening torque | 5 N·m, set with a torque wrench on dry threads. EVE's specification (version C, table 7) gives 6 N·m as the maximum torque on the poles. The supplier quoted 8 to 10 N·m, which is above that limit |

What this fixes in the design:

- The link bar sits directly on the collar. The current flows through that ring of contact, about 64 mm², which is 2.3 A/mm² at 150 A.
- Sense and supply leads go on top of the bar, never between the bar and the collar.
- There is room on the stud for a 2 mm bar, one lead ring and a flange nut, with about 1.5 mm of thread to spare. So: bars no thicker than 2 mm, one ring per stud, no separate washer. Where a stud needs two leads, both wires are crimped into one ring.
- Link bars are flexible, so cell swelling does not pull on the studs. The cell datasheet allows no more than 700 N on a terminal.
- The board and its cover must clear the nut tops, about 15 mm above the cell lid.

## Control

- One microcontroller on the high-voltage side runs the solar, rail and output stages.
- One microcontroller on the battery side runs the battery stage and talks to the modules.
- A 10.1-inch ESP32-P4 touch display on the user-safe side provides the dashboard, settings, Wi-Fi and Home Assistant link over MQTT. The inverter runs without it.

## Protection that does not depend on software

- Main battery fuse and DC breaker.
- Fuse on every cell sense line and every output.
- Hardware over-current trip on every power stage.
- Dead-time enforced by timer hardware.
- Safety loop through all battery modules.
- Surge protection on solar and grid inputs.
- Earth-leakage monitoring, because the solar inputs are not isolated from the AC side.

## Open items

- Ask the cell supplier which document their 8 to 10 N·m figure comes from. EVE's own specification gives 6 N·m maximum, and welded studs break off if over-tightened. Until that is settled the design uses 5 N·m.
- Battery module board: the checks listed in `hardware/battery-module/kicad/README.md`.
- Every candidate part needs checking against its datasheet and stock.
