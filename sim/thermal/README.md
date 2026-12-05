# Temperature and humidity study

Estimates how hot each part of the main unit and the battery gets, how much power the unit can hold in a hot room, and how damp the circuit boards get, in six Nigerian climates.

Nothing here is a measurement. The losses are estimated from typical datasheet values for the kind of part in the parts list, and the cooling from the size of the heatsink and fans. The check at the end of "Power against room temperature" shows what happens if those estimates are well off.

## How to run

```bash
python3 run_thermal.py
```

This takes under a minute. It rewrites `results.md` and the plots in `plots/`. Needs Python with numpy and matplotlib.

| File | What it holds |
|---|---|
| `losses.py` | Heat produced in each stage at any operating point. Checked against `sim/battery-stage/` (winding current within 2%) |
| `network.py` | Heat paths: transistor to heatsink to air, with the air warming as it passes; transformers, inductors and capacitors; short overloads resolved inside the mains cycle |
| `mission.py` | One day in 5-second steps: weather, room, loads, solar, grid cuts, battery charge and temperature, humidity at the boards |
| `run_thermal.py` | Runs everything and writes the tables |

## Results in short

**Full power in a hot room.** The unit holds 12 kW continuously up to a 50 °C room with a clean filter. Heat is 550 to 680 W at 12 kW (about 95% efficient). The hottest transistor junction is 94 °C against a limit of 125 °C. The heatsink runs only 12 to 14 K above the room.

**The filter inductors and transformers set the limit, not the transistors.** They depend on moving air. With the wound parts as designed in `hardware/magnetics/`, the filter inductors have the least margin: 13 K at 12 kW in a 50 °C room. With the filter half blocked the unit holds 11.7 kW at 45 °C and 10.9 kW at 50 °C. Badly blocked, 9.0 kW at 45 °C.

**If the estimates are wrong.** With every loss 40% higher and all cooling 30% worse, the unit still holds 9.3 kW at 45 °C.

**Fans.** If both stop at full power in a 45 °C room, the first limit is passed after about 7 minutes. That is ample time for the firmware to react to the fan speed signals.

**Short overloads.** A dead short held at the current limit for 0.4 s takes the freewheel diodes to 151 °C. Held for 0.1 s it is 140 °C. Motor starts and the 119% overload reach about 130 °C.

**Altitude.** At 1,200 m (Jos) the thinner air adds about 4 K to the transformers. No change is needed.

**Capacitors.** In a 40 °C room the rail capacitors would last 21 years at continuous full power. Over real days the figure is 25 years or more.

**Battery.** Cell temperature decides battery life. EVE gives 8,000 cycles at 25 °C and 3,000 at 45 °C. Over the simulated days the cells average 34 °C in the Lagos rainy season and 44 °C on a record day in the north, because the room, the inverter's heat and the battery's own heat add up. New cells stay under their 60 °C limit even at 12 kW for two hours in a 45 °C room. Cells at the datasheet's resistance limit would reach 60 °C after about an hour.

**Humidity while running.** The unit's own warmth keeps its boards at or below 80% relative humidity in every climate. The battery's boards stay below 80% as well.

**Humidity while switched off.** In the Lagos rainy season, boards in a switched-off system sit above 80% for 16 hours a day and reach 96%. The cells come within 1.2 K of the dew point. On the Jos plateau it is 95% and 10 hours.

**Cold parts in damp air.** A battery kept in an air-conditioned room collects water for about 3 hours if warm outside air is let in. A unit delivered from a cooled vehicle needs about an hour before its transformers are dry, and the battery over 4 hours.

**Idle power.** With the output on and nothing connected the unit draws about 94 W, or 2.3 kWh a day. About 30 W of that is the estimated ripple heat in the two filter inductors, the least certain figure in the wound-part designs. At 300 W of load the unit is only 71% efficient.

## What this changed in the design

| Finding | Change |
|---|---|
| Freewheel diodes reach 151 °C in a 0.4 s dead short | A dead short (output below 50 V) is now held for at most 0.1 s. Overloads with the voltage still up keep their longer times |
| Transformers and filter inductors are the first parts to overheat when airflow falls | Each transformer and each filter inductor has its own temperature sensor, and the firmware reduces power on that reading. At light and medium load when hot, the power is shared over all three stages instead of one or two |
| Both fans stopped | Power is limited to 2 kW within 5 minutes. The model allows more, but its no-fan figures are the least certain |
| A blocked filter cannot be seen directly | The firmware compares temperature rise with power and warns when it is 30% above the value learned with a clean filter |
| Boards in a switched-off system stay damp for most of the day in the rainy season | Both boards are coated. Spacings on the mains and rail parts of the main board follow the rules for damp, dirty conditions. The filter capacitors are a humidity-rated grade. The installation guide says to leave the unit in standby rather than switch it off |
| Water forms on cold parts brought into damp air | Installation rule: let the inverter stand for 1 hour and the battery for 5 hours in the room before first switching on. Do not put the battery in an air-conditioned room that is opened to outside air |
| Cell temperature decides battery life | The battery goes in the coolest shaded and ventilated place available, not in a small closed room with the inverter. Firmware reduces battery power above 50 °C and stops at 58 °C |
| 94 W idle draw | Fans stop when the unit is cool. An economy mode for very light load is an open item |
| Rail-side transistors are 150 mΩ hot, not 80 mΩ | Now used in `sim/battery-stage/`. Loss per stage rises by 5 to 20 W. The 80 mΩ part stays: its junction reaches only 72 °C |

## Climate figures used

Rounded monthly values from public climate tables. They are typical days, except the record day.

| Case | Outdoor temperature (°C) | Dew point (°C) | Notes |
|---|---|---|---|
| Lagos, rainy season | 24 to 28.5 | 23.5 to 24.5 | Humidity 80 to 97% |
| Lagos, hottest month | 26 to 33 | 24.5 to 25.5 | |
| Kano, hot season | 24 to 40 | 6 to 8 | |
| Northern record day | 29 to 44 | 5 to 8 | Kano recorded 44 °C in April 2024. Run with the filter half blocked |
| Kano, Harmattan | 13 to 30 | −2 to 0 | Dusty: run with the filter half blocked |
| Jos plateau | 17 to 25 | 16.5 to 17.5 | 1,200 m: air density 87% of sea level. From memory, not from a table |

The room is a small ventilated store. It runs 2 to 5 K above outdoors because of sun on the walls and the heat of the equipment.

Sources: [WeatherSpark, Lagos](https://weatherspark.com/y/48821/Average-Weather-in-Lagos-Nigeria-Year-Round), [timeanddate, Lagos](https://www.timeanddate.com/weather/@9485474/climate), [WeatherSpark, Kano](https://weatherspark.com/y/58596/Average-Weather-in-Kano-Nigeria-Year-Round), [Weather Atlas, Nigeria in April](https://www.weather-atlas.com/en/nigeria-weather-april), [Weather Atlas, Nigeria in January](https://www.weather-atlas.com/en/nigeria-weather-january).

## Spacing on the boards in damp conditions

These distances along the board surface are from memory of IEC 60664-1 for ordinary board material. They must be checked against the standard before layout.

| Working voltage | Clean, dry (coated board or sealed) | Damp and dirty |
|---|---|---|
| 250 V | 2.5 mm | 4.0 mm |
| 500 V | 5.0 mm | 8.0 mm |
| 630 V | 6.3 mm | 10 mm |

Between the user-safe side and the power side the distance doubles. The battery module board already keeps 8 mm across its isolating parts.

## Limits of this study

- Losses are estimates, probably within 30%. The transformers and inductors are the designs in `hardware/magnetics/`: calculated, not measured. Their heat paths to the air are still rule-of-thumb figures.
- The heat paths are single lumps. A real layout has hot spots that this cannot see.
- The no-fan figures depend on how well the enclosure vents by itself, which is a guess.
- Short-overload results use typical thermal data for the transistor package, not the chosen part's.
- The room and battery heat-loss figures suit a small store with some ventilation. A sealed cupboard would be hotter.
- Humidity is computed for surfaces at the temperature of the part they sit on. Dust, salt and coating quality are not modelled.

Before the design is fixed, the first prototype needs a heat run with thermocouples on the transformers, the filter inductors, the freewheel pair and the capacitors.
