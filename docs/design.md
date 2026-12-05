# Design summary

Revision D. This records the design after four reviews (two red-team reviews, GPT and Gemini), after the main unit's boards were drawn, and after its transformers and inductors were designed. The reasons for each review change are in `docs/review/findings.md`. Costs and part choices are in `bom/`. The boards and the wound parts are in `hardware/`.

Nothing here has been built or tested.

## Where and how it will be used

- First use is one personal installation in Nigeria: 230 V, 50 Hz, single-phase.
- The grid fails often and its voltage swings widely. A generator may be connected to the grid input.
- The unit does not export to the grid. Export stays off unless it is deliberately switched on in the settings.
- The site is hot and dusty, with frequent lightning.
- A product version may follow. The personal build leaves out some certification items, but keeps board space and connectors for them (see "Kept for a later product").

## Ratings

| Item | Value |
|---|---|
| Output | 230 V, 50 Hz, 12 kVA. 12 kW at power factor 1, from the battery alone or with solar |
| Output in high heat | About 10 kW above 40 °C ambient; to be confirmed by a heat test |
| Output 1 | 2.5 kVA, 16 A fuse |
| Output 2 | 3.5 kVA, 20 A fuse |
| Output 3 | 6 kVA, 32 A fuse |
| Battery | 32 EVE LF280K cells in series, 80 to 117 V, 28.7 kWh |
| Battery current | About 125 A at 12 kW with the battery at 102 V; up to 160 A at 80 V |
| Solar | 2 tracked inputs, each up to 9 panels, 500 V maximum open-circuit, about 18 A |
| Internal rail | 420 to 470 V when working; may float up to 500 V on cold, unloaded strings; hardware trip at 520 V |
| Grid input | 63 A, with a software-set current limit |

The three outputs add up to 12 kVA and share one bridge, so the total is limited to 12 kVA whatever the split.

## Power stages

### Battery stage

- Three identical two-way isolated stages of 4.3 kW each (dual active bridge), switching at 50 kHz and spaced a third of a cycle apart.
- Transformer ratio 4.2. Series inductance 3.0 µH seen from the battery side, built as about 53 µH on the rail side, within 20%.
- Each stage has two 40 µF film capacitors at the battery-side bridge as well as four electrolytics. The film parts carry most of the ripple current.
- Both windings have a blocking capacitor, the core has a small gap, and each stage has a current sensor that reads DC. Together these stop a small timing error from saturating the transformer.
- The transformer is a ferrite E 65/32/27 core with 5 turns of copper foil on the battery side and 21 turns of triple-insulated litz wire on the rail side; that wire is the safety barrier. The series inductor is 12 turns on the same core size with a 2.5 mm gap. Build sheets are in `hardware/magnetics/`.
- Each stage has its own 80 A fuse.
- The battery-side controller times both bridges of all three stages. Signals to the rail-side bridges cross the isolation through reinforced isolated drivers.
- Battery-side transistors are 200 V parts. If the measured turn-off spike passes 160 V, they change to 250 V parts.
- Short-term rating: 5.2 kW per stage and 200 A from the battery for up to 1 second. A 12 kW load needs about 12.4 kW from the stages, so without this any overshoot would shed an output. The winding current is then 71 A RMS and 96 A peak.
- At light load one stage runs and the others stop. Below about 500 W the running stage works in bursts. The control loop works on measured current, because the simulation shows a calculated phase is wrong at light load.

Simulation results are in `sim/battery-stage/`. Loss per stage at full power is 100 to 180 W including switching and core loss (`sim/thermal/`).

### Rail

- Sixteen 1,200 µF 315 V capacitors, connected as eight series pairs: 4,800 µF rated 630 V. Balancing resistors keep each pair equal, and the midpoint voltage is measured.
- The target is 4.2 times the battery voltage, kept between 420 and 470 V. It rises above that only when a solar string needs it.
- The rail voltage loop is slow, so the 100 Hz ripple of a single-phase output stays in these capacitors and out of the battery.
- A switched resistor drains the rail after shutdown.
- An over-voltage trip at 520 V stops all switching without software.

### Solar stage

- One boost stage per string, feeding the rail. A bypass diode carries the current when the string voltage is above the rail.
- Each boost inductor is 0.8 mH: 60 turns of litz wire on an amorphous metal cut core (size AMCC-63). It loses 16 to 22 W at full sun.
- A lockable DC isolator switch on both strings.
- Boost diodes are 30 A silicon-carbide parts.
- No string fuses: with two separate inputs, one string cannot feed a fault in the other.
- Panel insulation to earth is tested before each start.

### Output stage

- One 12 kVA bridge with two extra freewheel switches (the arrangement known as HERIC). It uses ten 650 V 75 A transistors: two in parallel in each of four positions, plus the two freewheel switches.
- One 0.35 mH inductor in the live line and one in the neutral line. Rated 55 A RMS; the inductance holds to 90 A. Each is 44 turns of flat wire on an amorphous metal cut core (size AMCC-125) and loses about 37 W at full power.
- The 9.4 µF filter capacitor has a damping branch across it: 18.8 µF in series with 3.3 Ω. Without it the filter rings against electronic loads. A varistor across the capacitor absorbs the spike when a house breaker opens under load.
- The filter capacitors are a humidity-rated grade.
- This arrangement keeps the voltage between the panels and earth steady, which keeps leakage current through the panels low. That matters because the solar inputs are not isolated from the AC side.
- The bridge feeds a shared AC bus. The grid and the three outputs all connect to this bus through relays.
- While the grid is present, the bridge runs backwards as the charger.
- Into a dead short (output below 50 V) the bridge supplies up to 90 A peak for at most 0.1 s. It then stops, opens the relay of the faulted output with no current flowing, and restarts for the other outputs. The other outputs lose power for about 50 ms. The first limit of 0.4 s took the freewheel diodes to 151 °C.
- Overloads with the voltage still up are allowed longer: 250% of an output's rating for 0.5 s, 150% for 2 s and 110% for 5 s, so that motors can start.

This replaces the earlier three separate output legs with a shared 50 Hz neutral leg. That design could not keep the three outputs independent and had no way to isolate a failed leg.

### Grid connection

- Four relays: two in series in the live line and two in the neutral line. Voltage is measured on both sides, so a welded contact is found before the next connection.
- A separate relay bonds neutral to earth only while the unit runs off-grid. It has a monitoring contact, and it is interlocked so that it cannot be closed while the grid relays are closed.
- A 63 A fuse on the grid input.
- An earth-leakage sensor with all AC conductors passing through it.
- A shunt with an isolated amplifier measures DC in the output, and a hardware detector trips on DC or over-voltage on the AC bus.
- The interference filter has no more than about 14 nF to earth, to keep earth-leakage current low.
- All 63 A of the grid input can pass to any output. Charging takes whatever is left under the grid current limit.
- An external manual bypass switch is recommended, so the house can run from the grid while the unit is being serviced.

## Load shedding

Software decides which outputs run. A relay on each output carries out the decision, so a shed output is truly disconnected.

| Output | Rating | Typical loads | Example shed level |
|---|---|---|---|
| 1 | 2.5 kVA | Lights, router, phone charging | 10% |
| 2 | 3.5 kVA | Fridge, freezer, sockets | 30% |
| 3 | 6 kVA | Air conditioners | 80%, or only on grid or surplus solar |

- Each output has its own current sensor and fuse. An overloaded output is shed on its own without stopping the others.
- When the grid fails, all three outputs see a break of 10 to 20 ms while the unit opens the grid relays and takes over. Computers and routers ride through this; a few sensitive devices may restart.

## Battery

- Four identical 8-cell modules, about 26 V each, so a single module is safe to touch.
- The cells have welded M6 studs. Link bars, sense leads and the board's supply lead go over the studs under a flange nut. Details are in "Cell terminals" below.
- Each module has a bolt-on board with the cell-monitor chip, balancing, temperature sensors and lights. The schematic (revision 0.2) and a first board layout are in `hardware/battery-module/kicad/`. The board is 150 × 100 mm and mounts on the module's end plate; the cell leads reach it through the harness plug. An earlier concept had a 576 mm board lying along the cells.
- The ten leads from the studs come to the board through one keyed plug. Each lead has a fuse at the stud end. The harness is checked with a test plug before it is plugged into the board.
- Modules connect with keyed power jumpers and an 8-wire data cable. The cable carries isolated CAN, 5 V from the main unit, and two hardware permit loops.

### Permit loops

- There are two loops through all four modules: one permits charging, one permits discharging.
- A module opens the charge loop when a cell is too full or too cold to charge. It opens the discharge loop when a cell is too empty. Either fault leaves the other direction working, so a full battery does not cut off the house.
- A module's switch in each loop is closed only while the monitor chip reports no fault and the module's processor keeps toggling its "alive" signal.
- The main unit passes a small current round each loop and checks for the 1 kΩ of the end plug. More means the loop is open. Less means it is shorted.
- If a loop is open and current still flows in the forbidden direction for about a second, a hardware circuit opens the battery contactor. If both loops are open, the contactor opens.

### Battery disconnect

The battery stage no longer acts as the disconnect. In order from the battery:

1. Main fuse: 200 A, able to interrupt 20 kA.
2. Manual switch, for isolating the battery during work.
3. Keyed power plug with a pilot contact. Pulling the plug opens the contactor before the power pins part.
4. Contactor: 200 A, opens whenever its coil loses power.
5. Pre-charge resistor and relay across the contactor. They charge the input capacitors gently before the contactor closes.
6. One 80 A fuse per battery stage.

- A lockout stops the contactor closing onto a reversed battery.
- The internal supply takes its battery feed through its own 2 A fuse.
- Hardware trips open the contactor at 130 V and at 250 A, without software. The level was 125 V; the simulation showed 124 V when the contactor opens during charging, which would have caused needless trips.
- The contactor coil is powered only while the battery-side controller toggles its "alive" signal.

## Start-up and shutdown

Start-up:

1. The internal supply starts from the battery, the rail (solar) or the grid, whichever is present.
2. The controller reads all four modules, checks both permit loops and checks the battery polarity and voltage.
3. The pre-charge relay closes. When the capacitors are within 5 V of the battery, the contactor closes and the pre-charge relay opens. If this takes more than 3 seconds, the unit stops with a fault.
4. The rail is raised slowly from the battery stage, from solar, or from the grid through the inrush limiter.
5. The output bridge starts, the relays are tested, and the outputs are switched on in order.

Shutdown and storage:

- On any hardware trip, gate-drive power is removed, the contactor opens, and the fault is latched until it is cleared by hand.
- For storage, the internal supply switches itself off so that it does not drain the battery. The module boards go into their shutdown state. A button on any module, or power on the data cable, wakes them.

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
| Tightening torque | 5 N·m, set with a torque wrench on dry threads. EVE's specification (version C, table 7) gives 6 N·m as the maximum torque on the poles. The supplier quoted 8 to 10 N·m, which is above that limit. The owner confirmed 5 N·m on 2026-12-04 |

What this fixes in the design:

- The link bar sits directly on the collar. The current flows through that ring of contact, about 64 mm², which is 2.5 A/mm² at 160 A.
- Sense and supply leads go on top of the bar, never between the bar and the collar.
- There is room on the stud for a 2 mm bar, one lead ring and a flange nut, with about 1.5 mm of thread to spare. So: bars no thicker than 2 mm, one ring per stud, no separate washer. Where a stud needs two leads, both wires are crimped into one ring.
- Link bars are flexible, so cell swelling does not pull on the studs. The cell specification allows no more than 700 N on a terminal.
- No thread-locking compound. It changes the clamp force at a given torque. Nuts are marked with paint after tightening.
- The board and its cover must clear the nut tops, about 15 mm above the cell lid.

## Control

- One microcontroller on the rail side runs the solar stages, the rail and the output bridge.
- One microcontroller on the battery side times the battery stages, runs the contactor and pre-charge, and talks to the modules.
- A 10.1-inch ESP32-P4 touch display on the user-safe side provides the dashboard, settings, Wi-Fi and Home Assistant link over MQTT. Its data link has reinforced isolation. The inverter runs without it.
- Each controller toggles an "alive" signal. Relay coils, the contactor coil and gate-drive power exist only while it toggles, so a frozen controller shuts the unit down.

## Boards of the main unit

The main unit is five board designs, not one. A single board would be about 400 × 350 mm, too large for low-cost assembly, and one fault would scrap it. Separate boards can be built and proved one at a time.

| Board | Size (mm) | What is on it |
|---|---|---|
| Battery stage, three per unit | 245 × 115 | Both bridges of one 4.3 kW stage, their drivers and capacitors. The isolation barrier runs across it |
| Rail and solar | 262 × 190 | The sixteen rail capacitors, the bleed switch, both solar boost stages |
| Output bridge | 200 × 125 | Ten transistors, drivers, four isolated gate supplies, the bridge current sensor |
| AC | 240 × 172 | Filter capacitors, three output relays and sensors, voltage measuring, insulation test, relay drivers |
| Control | 228 × 150 | Both controllers, regulators, every hardware trip, the links between sides and to the display |

Ribbons no longer than 200 mm join the control board to the others. Transformers, inductors, the grid relays, fuses, surge parts, the contactor and three bought supply modules are mounted off the boards. The full description, connector tables and ordering steps are in `hardware/main-unit/README.md`.

What changed when the boards were drawn:

- The internal supplies are bought modules: battery to 12 V, battery to an isolated 15 V, and rail or grid to 15 V. The last must accept up to 520 V DC, which ordinary mains modules do not.
- The output bridge takes its gate supplies from four bought isolated modules.
- Solar currents are measured with shunts, not Hall sensors.
- All three output relays are the same 33 A part. The largest output is fused at 32 A.
- The grid relays, the neutral-to-earth relay, the fuses and the start-up limiter sit off the AC board, on their own plate.
- The battery-side controller is the 64-pin part.
- The output filter capacitor is 9.4 µF and the damping branch 18.8 µF, from 4.7 µF parts.


## Transformers and inductors

Designed in `hardware/magnetics/`, with a build sheet, a drawing and tests for each. All figures are calculated; none is measured.

| Part | Per unit | Core | Winding | Heat at full power |
|---|---|---|---|---|
| Battery-stage transformer, 4.3 kW | 3 | Ferrite E 65/32/27 | 5 turns of copper foil; 21 turns of triple-insulated litz wire | 17 to 20 W |
| Battery-stage series inductor, 52 µH | 3 | Ferrite E 65/32/27 with a 2.5 mm gap | 12 turns of the same litz wire | 6 to 14 W |
| Solar boost inductor, 0.8 mH | 2 | Amorphous metal cut core AMCC-63 | 60 turns of litz wire | 16 to 22 W |
| Output filter inductor, 0.35 mH | 2 | Amorphous metal cut core AMCC-125 | 44 turns of flat wire 5.6 × 4.0 mm | 37 W |

- The transformer's magnetising inductance is 90 µH, set by a 0.05 mm spacer in each leg. Its leakage, about 1.5 µH, counts toward the stage's 53 µH.
- The boost and filter inductors use amorphous metal cores because they need far less copper than powder cores of the same rating. Their cost is heat near the gaps from the switching ripple. Litz wire in the boost inductor and a band left clear of copper in the filter inductor keep that down.
- With these parts in place of the earlier guesses, full-power heat rises by 25 to 30 W and idle draw from 61 to 94 W. The unit still holds 12 kW in a 50 °C room.

## Protection that does not depend on software

- Main battery fuse, one fuse per battery stage, grid fuse, and a fuse on every output and every cell sense lead.
- Battery contactor opened by: either permit loop with current in the forbidden direction, battery over-voltage (130 V), battery over-current (250 A), loss of the alive signal, or pulling the battery plug.
- Rail over-voltage trip at 520 V.
- Over-current trip on every power stage, latched, removing gate-drive power.
- DC and over-voltage detector on the AC bus.
- Dead-time enforced by timer hardware.
- The cell-monitor chip on each module trips on its own limits without the module's processor.
- Surge protection on the solar and grid inputs.
- A reversed solar string is detected and reported before start. The string's own current limit should keep the parts safe; this is to be checked against the heat in the boost switch's diode.
- Earth-leakage sensing, because the solar inputs are not isolated from the AC side.

## Heat

Estimates from `sim/thermal/`, not measurements.

- Heat at 12 kW is 550 to 680 W, which is about 95% efficient. With the output on and nothing connected the unit draws about 94 W. About 30 W of that is ripple heat in the two filter inductors, an estimate that the first prototype must check.
- The unit holds 12 kW continuously up to a 50 °C room with a clean filter. The hottest junction is then 94 °C against a 125 °C limit.
- The filter inductors and the transformers are the first parts to overheat when airflow falls, so each has its own temperature sensor. The filter inductors have the least margin: 13 K at 12 kW in a 50 °C room. With the filter half blocked the unit holds 11.7 kW at 45 °C.
- The heatsink runs only 12 to 14 K above the room at full power. It can probably be made smaller once a prototype has been measured.
- Fans report their speed. If both stop, power is limited to 2 kW within 5 minutes. Fans stop when the unit is cool.
- Air inlets have washable dust filters. The firmware compares temperature rise with power and warns when the filter needs cleaning.
- Rail capacitor life is over 20 years in a 40 °C room.
- At 1,200 m altitude the transformers run about 4 K hotter. No change is needed.
- The unit is for indoor use: an enclosure that keeps fingers out, with filtered air inlets. It is not weatherproof.

## Humidity and dust

- While the unit runs or stands by, its own warmth keeps its boards at or below 80% relative humidity in every Nigerian climate tested.
- Switched off in the rainy season, boards sit above 80% for up to 16 hours a day and reach 96%. So the main unit's boards and the battery module boards are coated, and the installation guide says to leave the system in standby.
- Spacings on the boards as drawn: 8 mm of bare board between the battery side, the rail side, the display link and earth; 2.5 mm between copper at different voltages within the rail side (1.3 mm at a surface-mount pad); 1.0 mm within the battery side. The 2.5 mm figure assumes a coated board in a filtered case. The barrier to the display is 8 mm, not the doubled figure an earlier revision called for: the isolator chip's body sets that limit. All of these are to be checked against IEC 60664-1 and IEC 62109-1 before any product is sold.
- Parts moved from a cool place into damp air collect water. Let the inverter stand for 1 hour and the battery for 5 hours in the room before first switching on.
- Do not keep the battery in an air-conditioned room that is opened to outside air: the cold cells collect water for about 3 hours each time.
- During the Harmattan the filters need checking monthly.

## Battery temperature

- Cell temperature decides battery life: EVE gives 8,000 cycles at 25 °C and 3,000 at 45 °C. In the simulated days the cells average 34 °C in Lagos and 44 °C on a record day in the north.
- Put the battery in the coolest shaded, ventilated place available, and not in a small closed room with the inverter. The inverter adds 4 to 5 kWh of heat a day.
- New cells stay under their 60 °C limit at 12 kW for two hours in a 45 °C room. Aged cells may not, so the firmware reduces battery power above 50 °C and stops at 58 °C.
- Charging stops below 0 °C.

## Firmware requirements from the reviews

These need no extra hardware, but the design relies on them.

- Read back the monitor chip's settings at every start, and keep both permit loops open if they are wrong.
- Balance only when all eight cell readings are plausible. Never balance neighbouring cells together. Stop balancing briefly before deciding whether it is too cold to charge.
- Correct cell readings for the voltage across the link bars, using the measured current.
- Raise an alarm when a cell reads zero or a sense lead is open.
- Send the state of charge to the modules for their gauge lights.
- Load module firmware over the data cable. The programming header is for bench use only.
- Test the relays, the permit loops and the hardware trips at every start.
- Watchdogs on both controllers, and no charging below freezing.

## Firmware requirements from the simulations

Found in `sim/system/` and `sim/thermal/`. The cases named failed until the behaviour was added.

- The battery stages always hold the rail. The rail loop averages over half a mains cycle, with a fast path when the rail is more than 20 V off target.
- Fast load shedding: when the battery stages are at their limit, the load needs more than they can give and the rail is 25 V below target, output 3 opens within about 10 ms. If the rail still falls, the output voltage is folded back, and the unit stops cleanly if that lasts 60 ms.
- The charger cuts its current at once when the rail rises 18 V above target. Otherwise a module that stops charging trips the rail in 17 ms.
- The solar stages stop at 500 V on the rail and are held back from 8 V above target.
- Voltage control includes correction at the 3rd, 5th and 7th harmonics. Distortion with 3 kW of electronic load is then 2.8%, against 13 to 18% without.
- On a weak grid the charger backs off as the voltage nears the lower limit.
- After three grid losses in a short period, the unit waits four times longer before reconnecting, then sixteen times.
- By default the bridge does not feed the AC bus while the grid relays are closed. Feeding it needs a proper islanding test first.
- When the battery contactor opens during charging, the battery stages stop within half a millisecond.
- Grid loss is detected in about 2 ms from the waveform. The break at the outputs is then set by the relays: 10 to 16 ms typically, up to 32 ms with slow relays.
- Power is reduced on transformer, filter inductor, heatsink and cell temperature, and shared over all three battery stages when the transformers are hot.

## Settings that matter in Nigeria

All of these are firmware settings, not hardware changes.

- Wide grid window: the unit accepts a wide range of voltage and frequency before it disconnects, with separate, wider limits for a generator.
- Generator mode: the charging current limit is set to the generator's size, and the unit follows a frequency that drifts.
- No export by default.
- Fast reconnection and disconnection rules follow the local grid code only if export is ever enabled.

Outside the unit, the installation needs surge arresters on the grid supply and at the solar array, and a good earth. The unit's own surge parts are not enough for a nearby lightning strike.

## Kept for a later product

The personal build leaves these out. Board space, connectors or mounting points are kept for them.

| Item | Why a product needs it |
|---|---|
| Second, independent over-voltage protector on each module | Battery safety standards expect protection to survive one failed part |
| Heat barriers between cells and a metal battery enclosure | Limits the spread of a cell fire |
| Arc detection on the solar inputs | Required in several markets |
| Certified earth-leakage sensor and pilot contacts on every power plug | Certification |
| Grid-code functions (anti-islanding tests, export limits, reconnection timing) | Needed wherever export is allowed |
| A written production test: insulation, earth continuity, every protection | Every unit sold must be proven safe |

## Open items

- Confirm the coil holding voltage of the chosen grid relay from its datasheet. The reviewers' figure could not be checked.
- Design the harness test plug.
- Battery module board: the checks listed in `hardware/battery-module/kicad/README.md`.
- Battery module board layout: it passes KiCad's rule check but no person has reviewed it. Order prototypes only. The owner still has to agree to the end-plate mounting. See `hardware/battery-module/jlcpcb/README.md`.
- Main unit boards: all five pass KiCad's rule checks, but no person has reviewed the layouts and nothing is built. Order prototypes only. The list of what is unchecked is in `hardware/main-unit/README.md`.
- The owner still has to agree to the changes listed under "Boards of the main unit".
- Choose the three supply modules. The one fed from the rail must accept up to 520 V DC.
- Transformers and inductors: make one of each from the build sheets in `hardware/magnetics/` and run the tests listed there before winding the rest. Nothing is built or measured yet.
- Measure the idle draw and the filter inductor temperature on the first prototype. The 94 W idle figure rests on the least certain estimate in the wound-part designs.
- Choose the 63 A interference-filter choke once the filter as a whole is designed.
- Drawings for the other parts off the boards: the grid relay plate, heatsink and enclosure.
- An economy mode for very light load. The unit is only 71% efficient at 300 W.
- A heat run on the first prototype, with sensors on the transformers, the inductors, the freewheel pair and the capacitors.
- Relays faster than 6 ms to open would shorten the break on grid loss. Worth checking when the relay is chosen.
- Every candidate part needs checking against its datasheet and stock.
