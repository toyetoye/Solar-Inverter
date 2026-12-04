# Whole-system simulation

Tests how the complete inverter behaves under changing loads, sun, battery level and grid conditions. 34 named scenarios and 400 random cases.

Nothing here is a measurement. It is a model of a design that has not been built, with control code that has not been written. Its value is in finding sizing problems and stating what the firmware must do.

## How to run

```bash
python3 run_system.py
```

This takes about a minute and a half. It rewrites `results.md` and the plots in `plots/`. To run single cases and print their events:

```bash
python3 run_system.py G7 L9
```

Needs Python with numpy and matplotlib.

## What the model is

| Part | How it is modelled |
|---|---|
| Output bridge and filter | The 50 Hz waveform is simulated in 25 µs steps. The bridge is a voltage source limited by the rail, with the 0.7 mH filter inductance, the filter capacitor and a 20 kHz control loop with a one-step delay. Switching itself is averaged out |
| Battery stages | A power source that follows its command with a 0.3 ms delay, with power, current and battery-voltage limits and a loss formula fitted to `sim/battery-stage/` |
| Rail | 4,800 µF. Its voltage follows from the power going in and out |
| Battery | 32 cells: rest voltage against charge level, plus 20 mΩ |
| Solar | Two strings of nine 550 W panels with a panel curve, a tracker, and a control that backs off when the rail has nowhere to send the power |
| Grid | A voltage source behind resistance and inductance. It can sag, surge, drift in frequency, be cut at the meter, be cut upstream with the neighbours still attached, or be shorted. A generator setting adds droop |
| Relays | Operate 6 ms (open) or 12 ms (close) after the command, with ±2 ms spread. Once the contacts part, current keeps flowing through the arc until its next zero |
| Loads | Heaters, loads with a power factor, electronics with a rectifier and capacitor, and direct-on-line motors that draw 5.5 times running current while starting |
| Supervisor | Grid checking and synchronising, transfer on grid loss, load shedding, short-circuit clearing, and the hardware trips |

## Results in short

- All 34 named scenarios end as intended. One of them (B3) is a stop that cannot be avoided: the battery disconnects with nothing else feeding the unit.
- 398 of the 400 random cases met every limit. The two misses were grid losses with 32 ms below 70% voltage, against a 30 ms limit.
- The rail stayed between 374 V and 492 V in every case. The trip is at 520 V and the output needs about 350 V.
- Load steps of 12 kW, at any battery level, move the output voltage by less than 5%.

The full tables are in `results.md`.

## What the simulation changed in the design

These came out of cases that failed on the first pass. Each is now in the design summary.

| Finding | Evidence | Change |
|---|---|---|
| The filter capacitor rang against electronic loads, with peaks of 475 V | Case L7 before the fix | A damping branch across the filter capacitor: 20 µF in series with 3.3 Ω. About 7 W of loss |
| Electronic loads distorted the output by 13% to 18% | Case L7 with plain voltage control | The voltage control needs correction at the 3rd, 5th and 7th harmonics. With it, 3 kW of such load gives 2.8% |
| A 12 kW load step left the battery stages 4% of headroom, so any overshoot shed an output | Cases L1 to L3 before the fix | The battery stages get a short-term rating: 5.2 kW each and 200 A in total for up to 1 second. The inductor must not saturate below 30 A on the rail side |
| More load than the battery stages can supply emptied the rail in 60 to 80 ms and stopped the unit | Cases L8 and B4 before the fix | The firmware compares the power needed with the power available and opens output 3 within about 10 ms. If the rail still falls, the output voltage is folded back |
| When a module stopped charging, the rail passed 520 V in 17 ms and tripped | Case B1 before the fix | The charger reduces its current at once when the rail rises 18 V above target. This check runs at the full 20 kHz |
| With the battery full and the load removed, solar power lifts the rail at 4.6 V per millisecond | Case S3 | The boost stages stop at 500 V on the rail, and a slower control holds solar power back at 8 V above target |
| On a weak grid (0.4 Ω), drawing the full 63 A pulls the house voltage down to 205 V | Cases G1 to G7 | The charger backs off as the voltage nears the lower limit |
| Repeated cuts caused repeated reconnections | Case G7 | After three losses in a short period the unit waits four times longer before trusting the grid again |

## What the simulation confirmed, and its limits

**Grid loss.** The break at the outputs is set by the relays, not by the electronics. The loss is detected in about 2 ms. If the supply is simply opened at the meter, the outputs recover in 3 to 4 ms. If the neighbours are still on the line, or the line is shorted, the inverter is dragged down until the relays open and the arc clears: 10 to 16 ms in the named cases. In the random cases, 20 of 165 grid losses had more than 20 ms below 70%, and the worst was 32 ms with relays 50% slower than nominal. Computers normally ride through 20 ms.

**Short circuit on one output.** The bridge stops, the faulty output's relay opens with no current, and the bridge restarts. The other outputs lose power for about 50 ms. Some equipment will restart.

**Air conditioners.** One starting on a 6 kW base load is not noticeable. Two starting at the same instant hold the bridge at its 88 A limit, and the voltage sags to 160 V for a few cycles before both start. Staggering the starts avoids this.

**A breaker tripping in the house.** Chopping 9.5 kVA at the current peak gives a 507 V spike lasting under 1 ms. Equipment standards allow this, but a varistor across the filter capacitor is cheap and is added to the parts list.

**Contactor opening during charging.** The battery-side voltage reached 124 V against the 125 V hardware trip. The battery stage must stop charging within half a millisecond of losing the battery. A trip here is safe but a nuisance, so the trip level moves to 130 V. The capacitors are rated 160 V and the transistors 200 V.

**Feeding the house while connected to the grid.** With the inverter set to hold the grid to a 3 A limit, loss of the grid was detected in about 100 ms. This relies on the import margin. If this mode is ever enabled, a proper islanding test is needed. The safe default is not to feed the bus while the grid relays are closed.

**100 Hz ripple in the battery.** The model shows none, because the rail control averages over exactly half a mains cycle. In practice some will pass. The limit to design to is 10% of the battery current.

## What the model leaves out

- Switching ripple, dead time, sensor noise, offsets and limited resolution.
- A distorted or unbalanced grid.
- Transformer saturation and the light-load behaviour found in `sim/battery-stage/`.
- Contact bounce, and loads that draw DC (half-wave heaters).
- The battery management system's own timing: permit loops are switched as instant events.
- Heat. That is covered in `sim/thermal/`.
- Grid-check times are shortened to 0.4 s so the runs stay short. The real setting is tens of seconds.

The control gains in `model.py` are a working starting point for the firmware, not a tuned design.
