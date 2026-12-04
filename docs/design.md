# Design summary

Revision B. This records the design after four reviews (two red-team reviews, GPT and Gemini). The reasons for each change are in `docs/review/findings.md`. Costs and part choices are in `bom/`.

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
- Each stage has its own 80 A fuse.
- The battery-side controller times both bridges of all three stages. Signals to the rail-side bridges cross the isolation through reinforced isolated drivers.
- Battery-side transistors are 200 V parts. If the measured turn-off spike passes 160 V, they change to 250 V parts.
- At light load one stage runs and the others stop. Below about 500 W the running stage works in bursts. The control loop works on measured current, because the simulation shows a calculated phase is wrong at light load.

Simulation results are in `sim/battery-stage/`.

### Rail

- Sixteen 1,200 µF 315 V capacitors, connected as eight series pairs: 4,800 µF rated 630 V. Balancing resistors keep each pair equal, and the midpoint voltage is measured.
- The target is 4.2 times the battery voltage, kept between 420 and 470 V. It rises above that only when a solar string needs it.
- The rail voltage loop is slow, so the 100 Hz ripple of a single-phase output stays in these capacitors and out of the battery.
- A switched resistor drains the rail after shutdown.
- An over-voltage trip at 520 V stops all switching without software.

### Solar stage

- One boost stage per string, feeding the rail. A bypass diode carries the current when the string voltage is above the rail.
- A lockable DC isolator switch on both strings.
- Boost diodes are 30 A silicon-carbide parts.
- No string fuses: with two separate inputs, one string cannot feed a fault in the other.
- Panel insulation to earth is tested before each start.

### Output stage

- One 12 kVA bridge with two extra freewheel switches (the arrangement known as HERIC). It uses ten 650 V 75 A transistors: two in parallel in each of four positions, plus the two freewheel switches.
- One 0.35 mH inductor in the live line and one in the neutral line. Rated 55 A RMS, no saturation below 90 A.
- This arrangement keeps the voltage between the panels and earth steady, which keeps leakage current through the panels low. That matters because the solar inputs are not isolated from the AC side.
- The bridge feeds a shared AC bus. The grid and the three outputs all connect to this bus through relays.
- While the grid is present, the bridge runs backwards as the charger.
- Into a short circuit the bridge supplies up to 90 A peak for at most 0.4 s. It then stops, opens the relay of the faulted output with no current flowing, and restarts for the other outputs.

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
- Each module has a bolt-on board with the cell-monitor chip, balancing, temperature sensors and lights. The schematic (revision 0.2) is in `hardware/battery-module/kicad/`.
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
- Hardware trips open the contactor at 125 V and at 250 A, without software.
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
| Tightening torque | 5 N·m, set with a torque wrench on dry threads. EVE's specification (version C, table 7) gives 6 N·m as the maximum torque on the poles. The supplier quoted 8 to 10 N·m, which is above that limit |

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

## Protection that does not depend on software

- Main battery fuse, one fuse per battery stage, grid fuse, and a fuse on every output and every cell sense lead.
- Battery contactor opened by: either permit loop with current in the forbidden direction, battery over-voltage (125 V), battery over-current (250 A), loss of the alive signal, or pulling the battery plug.
- Rail over-voltage trip at 520 V.
- Over-current trip on every power stage, latched, removing gate-drive power.
- DC and over-voltage detector on the AC bus.
- Dead-time enforced by timer hardware.
- The cell-monitor chip on each module trips on its own limits without the module's processor.
- Surge protection on the solar and grid inputs.
- A reversed solar string is detected and reported before start. The string's own current limit should keep the parts safe; this is to be checked against the heat in the boost switch's diode.
- Earth-leakage sensing, because the solar inputs are not isolated from the AC side.

## Heat

- Expected loss at full power is 0.7 to 1.3 kW. The heatsink and two 120 mm fans are sized for 1.3 kW.
- Fans report their speed, so a stopped fan is detected. Air inlets have washable dust filters. The boards have a protective coating.
- Power is reduced as the heatsink, transformers or inlet air get hot.
- The unit is for indoor use: an enclosure that keeps fingers out, with filtered air inlets. It is not weatherproof.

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

- Ask the cell supplier which document their 8 to 10 N·m figure comes from. Until that is settled the design uses 5 N·m.
- Confirm the coil holding voltage of the chosen grid relay from its datasheet. The reviewers' figure could not be checked.
- Design the harness test plug.
- Battery module board: the checks listed in `hardware/battery-module/kicad/README.md`.
- Main unit schematic: not started. This summary and the parts list are the specification for it.
- Every candidate part needs checking against its datasheet and stock.
