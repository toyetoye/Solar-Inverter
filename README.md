# Solar Inverter

A 12 kW hybrid solar inverter with a built-in battery management system, designed to be as cheap as possible by letting software do the work that fixed components usually do.

## Status

Early design, Revision B. Nothing here has been built or tested on hardware yet. The design has been through four reviews by AI models (see `docs/review/`), and their fixes are applied. It still needs review by an experienced power-electronics engineer before any board is powered from a battery pack, a solar string or the mains.

## What is in this repository

| Folder | Contents |
|---|---|
| `docs/` | The design as agreed so far |
| `docs/review/` | The reviews, the verdict on each finding, and a pack to hand to another reviewer |
| `bom/` | Parts list with estimated costs, and the script that generates it |
| `hardware/battery-module/layout/` | The 8-cell battery module board: concept drawing of the board on the cells |
| `hardware/battery-module/kicad/` | The 8-cell battery module board: schematic, revision 0.2 (KiCad, with a PDF copy) |
| `sim/battery-stage/` | Circuit simulation of one 4.3 kW battery stage, with results |

## Build order

1. Battery module board (touch-safe, about 26 V).
2. Display unit, developed against a simulated inverter.
3. A touch-safe scale model of the inverter to prove the firmware.
4. Full-voltage power stages, one at a time.
5. The integrated main board.
6. Pre-compliance and certification testing.

## Tools

- Schematics and layout: KiCad 9
- Circuit simulation: ngspice (the netlists also open in LTspice)
- Control firmware: STM32CubeIDE
- Display firmware: ESP-IDF with LVGL

## Safety

The battery pack reaches 117 V DC and the internal rail reaches 500 V DC. Both can kill. Start every board on a current-limited bench supply at low voltage, prove each protection trip before raising the voltage, and never work alone on the high-voltage side.
