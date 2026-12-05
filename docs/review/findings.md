# Review findings and what was done about them

Two independent red-team reviews were run on 2026-12-04, followed by a comparison with three published designs and two outside reviews (GPT and Gemini). The full reports are in `red-team-system.md`, `red-team-battery-module.md`, `outside-review-gpt.md` and `outside-review-gemini.md`. This file gives the designer's verdict on each finding.

The owner approved all accepted changes on 2026-12-04. They are now applied as Revision B: the design summary, the battery board schematic (revision 0.2), the battery-stage simulation and the parts list.

## Summary

- 75 findings: 35 at system level (S1 to S35) and 40 on the battery module board (B1 to B40).
- All but a handful were accepted. None was rejected outright; a few got a different fix from the one the reviewer suggested.
- What survives from the first design: the isolated two-way battery stage, the rail that follows the battery, the bolt-on battery board, and load shedding decided by software.
- What did not survive: "no pre-charge circuit", "the battery stage is the battery disconnect", "two grid relays are enough", "no output relays", and the three output legs with a shared 50 Hz neutral leg.
- Parts cost rose from $983 to $1,566, excluding cells. Most of the rise is transformers, inductors and the heatsink, which were priced too low. The added safety parts are a smaller share. (The list now stands at $1,545: the simulations added $6 of output filter parts, and the smaller battery module board saves $27 across four modules.)

## Owner's decisions

| Question | Decision |
|---|---|
| Output stage | One bridge feeding a shared AC bus, with a relay per output |
| Battery disconnect | A contactor, not a trip coil on the breaker |
| Reversed-cell protection | A keyed harness plug, checked with a separate test plug |
| Remaining accepted changes | Apply all |
| Solar strings | 9 panels, 500 V limit, so rail capacitors are series pairs rated 630 V |
| Build type | Personal build now, product later: leave out certification extras but keep space for them |
| Country | Nigeria |

## What Revision B changed

| Earlier decision | Revision B | Findings |
|---|---|---|
| Three output legs sharing a 50 Hz neutral leg; no output relays | One 12 kVA bridge with freewheel switches, a shared AC bus, a relay and fuse per output | S1, S2, S15, S17, S25, S26 |
| No battery disconnect | Contactor that opens on loss of signal, pilot contact in the plug, fuse per stage, hardware over-voltage and over-current trips | S3, S5, S14, S32, B3 |
| No pre-charge | Pre-charge resistor and relay, with a reverse-polarity lockout | S5 |
| Two grid relays | Four relays with a welded-contact check, a monitored neutral-to-earth relay, a grid fuse | S4, S33 |
| Solar input feeds 500 V capacitors | Rail capacitors in series pairs rated 630 V; DC isolator switch; switched discharge resistor; trip at 520 V | S10, S11, S28 |
| Rail 380 to 470 V | Rail 420 to 470 V | S8, S9 |
| Three 4 kW battery stages | Three 4.3 kW stages with film capacitors, blocking capacitors and a DC-reading current sensor | S6, S7, S8, S27, S34 |
| Battery stage timed by two controllers | The battery-side controller times every bridge | S20 |
| One safety loop on a 6-wire cable | Charge-permit and discharge-permit loops on an 8-wire cable, closed by an end plug | B2, B9, B15, B30, B34 |
| Sense pads, on-board fuses, warning lights and clamp diodes | One keyed harness plug with a fuse at every stud; test plug | B1, B4, B5, B7, B12, B26, B31, B32, B38 |
| Separate sense and supply leads at the negative end | One negative lead; the chip's lowest input tied to ground through its input resistor | B6 |
| FET balancing switches | PNP transistors with a base resistor and protection diode | B18, B28, B29 |
| 32-pin processor on its internal oscillator | 48-pin processor with a crystal | B17, B23 |
| Basic-insulation CAN part | Reinforced part; 8 mm parts across the barrier | B16 |
| No wake path | Wake from the button and from the data cable | B11 |

## Where each finding now stands

| Status | Findings |
|---|---|
| In the design summary and parts list (Revision B) | S1 to S6, S8 to S15, S17, S20 to S22, S24 to S28, S31 to S35 |
| In the simulation rework | S7, S8, S19, S29, S30. Not done: a core that can saturate |
| In the battery board schematic, revision 0.2 | B1, B2, B4 to B7, B9, B11, B12, B15 to B18, B21 to B23, B25, B26, B28 to B32, B34 to B38 |
| Chip settings, listed in the schematic's README | B8, B10, B14, B19, B33 |
| Firmware requirements, listed in the design summary | S16, S23, S29 (burst mode), B5, B13, B19, B20, B24, B27, B40 |
| Bench tests still to do | B8, B18, B19, B40, S34 |
| Left for a product version, with space kept | S18, and the second protector, heat barriers, metal enclosure and arc detection |
| Done earlier | B39 and the stud torque |
| Still open | S33: the relay's coil holding voltage is unconfirmed. The harness test plug is not designed. The main unit has no schematic yet |

Some fixes differ from the "Proposed change" column in the tables below, which is kept as first written:

- **S1, S2, S17.** Replaced by the single bridge and output relays.
- **S3, S14.** A contactor replaces the breaker trip coil.
- **S9, S10.** One rail rule, 420 to 470 V. The hardware trip is at 520 V, not 490 V, because a cold unloaded string may lift the rail to 500 V.
- **S11.** Sixteen capacitors in series pairs, not ten in parallel.
- **B3.** An open loop with current in the forbidden direction opens the contactor.
- **B4, B5, B7.** The harness plug and test plug replace the arming plug and warning lights.
- **B17.** The 48-pin processor, because the 32-pin one has no crystal pins.
- **B25.** 2.2 nF on each temperature input. The chip's datasheet limits this capacitor to under 4 nF, so the 100 nF first suggested would have been wrong.

## System-level findings

| ID | Finding | Verdict | Proposed change |
|---|---|---|---|
| S1 | 50 Hz neutral leg steps the solar array voltage; leakage current to earth | Accepted | Neutral inductor (52 A) and fast neutral-leg transistors; neutral moves gradually. The array then carries a smooth 50 Hz voltage of 115 to 190 V RMS, as in other transformerless inverters, giving roughly 36 to 60 mA of leakage per microfarad of array capacitance. Leakage monitoring on all AC conductors |
| S2 | Shorted output transistor puts pulsed DC on a load; fuse cannot break 500 V DC | Accepted, different fix | Hardware DC and over-voltage detector on each output that stops all switching and opens the grid relays. DC-rated output fuses. No per-output relays |
| S3 | One 200 A fuse for three battery stages; nothing can open the pack on a partial fault | Accepted | Fast fuse per stage, trip coil on the breaker driven by the safety loop, fused feed to the auxiliary supply, main fuse rated 20 kA DC or more |
| S4 | Grid disconnection not single-fault tolerant; off-grid earthing undefined | Accepted | Four contacts with a welded-contact check before each connection; monitored neutral-to-earth bond relay; grid-side fuse |
| S5 | No pre-charge; battery bus over-voltage if disconnected while charging | Accepted | Pre-charge resistor and relay with a start interlock; hardware over-voltage trip at about 125 V; pilot contact in the power plug that opens the loop before the power pins part |
| S6 | Battery-side capacitors carry about four times their ripple rating | Accepted | Film capacitors for the high-frequency ripple; the three stages run a third of a cycle apart |
| S7 | Nothing prevents DC building up in the transformer | Accepted | Blocking capacitor on both windings, a small core gap, and peak-current balancing each half cycle |
| S8 | Almost no power margin at 80 V if the series inductance is 20% high | Accepted | Target 3.0 µH; rail held at 420 V or more below 90 V battery; a current loop per stage |
| S9 | 380 V rail too low while grid-connected | Accepted | Rail at least 415 V whenever the grid relays are closed |
| S10 | No margin on 500 V capacitors and 650 V transistors at 500 V open-circuit | Accepted | Owner to choose: 450 V string limit, or higher-rated capacitors. Hardware trip at 490 V either way |
| S11 | Rail capacitors at their ripple-current rating; 100 Hz ripple must be kept out of the battery | Accepted | Ten capacitors instead of eight; slow rail loop; stated limit on battery ripple |
| S12 | One power-device failure can destroy the controller that runs the protections | Accepted | Relay coils powered only while a toggling "alive" signal is present; hardware latch removes gate-drive power; series resistors and clamps on drive lines |
| S13 | Current sensors too coarse to meet the DC-injection limit | Accepted | Shunt with isolated amplifier on the grid leg |
| S14 | Pack can be drained past cut-off by standby loads | Accepted | Breaker trip coil (S3) and a sleep mode |
| S15 | Off-grid fault clearing and motor starting undefined | Accepted | Stated short-circuit current and time; shutdown within 0.4 s on a collapsed output; inductors sized for air-conditioner starting current |
| S16 | Grid-code functions absent | Accepted | Listed as firmware requirements once the country of installation is known |
| S17 | Grid-side figures inconsistent; no bypass | Accepted | State the limits: charging plus outputs 1 and 2 share 6 kW from the grid. External manual bypass switch recommended |
| S18 | Specific standards gaps | Noted | Scope depends on whether this is a personal build or a product for sale |
| S19 | Simulation too idealised for the conclusions drawn | Accepted | Add inductance spread, cable inductance, realistic capacitor resistance, a saturable core, and the case of a low battery under a high solar rail |
| S20 | Unclear which controller times the battery-stage bridges | Accepted | One controller times both bridges of every stage; isolated drivers carry the signals across |
| S21 | Parts cost nearer $1,450 than $983 | Largely accepted | Re-price magnetics, capacitors, heatsink and fuses; add the missing parts |
| S22 | Smaller rating items | Accepted | Larger boost diode, bar and fuse margins, bypass diodes on the 6 kW leg |
| S23 | Items not mentioned at all | Accepted | Add to the requirements list: fan failure, over-temperature derating, watchdogs, cold-charge inhibit, solar reverse polarity, arc detection, enclosure rating, production tests |

## Battery module board findings

| ID | Finding | Verdict | Proposed change |
|---|---|---|---|
| B1 | Leads from the studs are unfused along their length; temperature sensor leads have no protection | Accepted | Fuse at the ring end of every lead; strain-relieved connector on the board; insulated lug-type sensors with a series resistor and clamp |
| B2 | One loop for charge and discharge faults locks the pack out | Accepted | Two loops on an 8-wire cable. The main board allows current only in a permitted direction, enforced by a hardware comparator |
| B3 | What an open loop does in hardware is undefined | Accepted | An open loop removes gate-drive power from both bridges of every stage in hardware; both loops open also trips the breaker |
| B4 | Reversed cell overstresses the chip and turns on the balancer below | Accepted | Arming plug between the cell side and the chip side; warning lights work with the plug out |
| B5 | Mis-landed leads cause overheating the fuse does not clear | Accepted | Leads only long enough to reach their own stud; arming plug; firmware balances only when all eight readings are plausible; lower fuse rating |
| B6 | Chip's lowest input not tied to ground on the board | Accepted | Remove the separate S0 lead; tie the lowest input to ground on the board; low-resistance fuse in the negative lead. Adds about 1 mV of error on cell 1 |
| B7 | Swapped supply leads make D190 a short across the module | Accepted | D190 removed with B6; supply leads too short to swap; "supply polarity correct" light before arming |
| B8 | Loop driver depends on settings opposite to the chip's power-up defaults | Accepted | Settings written and read back at start-up; pins tested on the bench in reset, shutdown and each fault |
| B9 | Loop faults that fail closed are never detected | Accepted | "Alive" signal must toggle to keep the loop closed; end-of-line resistor and window check at the main board; loop self-test at start-up |
| B10 | Chip protection exists only after the processor configures it | Accepted | Prototypes: processor writes and verifies. Production: chips programmed on a fixture before fitting. Capacitor on the reset line |
| B11 | No low-power state and no way to wake the chip | Accepted | Wake signal from the data cable's 5 V; storage mode in firmware; lower loop-driver current |
| B12 | Fuse voltage and breaking ratings too low | Accepted | Fuses rated 125 V DC or more with a higher breaking rating |
| B13 | Readings include a link bar; one cell reads differently under load | Accepted | Fixed stud for every lead; firmware corrects for link resistance using the measured current. Option: use the chip's spare inputs to measure the links directly, which would also detect a loose nut |
| B14 | Open-wire detection not enabled | Accepted | Add to the settings list |
| B15 | Loop driver current and transfer margins | Accepted | Higher-gain part, loop current 0.5 mA or less, stated receiver threshold |
| B16 | Isolation distances not derived; 8 mm cannot be met with the parts chosen | Accepted | State what the data bus is referenced to, derive the distance, choose packages to suit |
| B17 | CAN runs from the internal oscillator | Accepted | Add a crystal |
| B18 | Balancing gate drive thin; drawing uses another FET's symbol and footprint | Accepted | Correct symbol and footprint; bench-test the gate drive |
| B19 | Neighbouring cells cannot balance together; heat is 6.7 W, not 5.5 W | Accepted | Correct the figure; check temperature under the cover |
| B20 | A shorted capacitor, diode or FET drains a cell permanently | Accepted | Crack-resistant capacitors; firmware alarm on a cell reading zero |
| B21 | Supply chain details | Accepted | Larger R3, larger C3, charge pump disabled in settings |
| B22 | Data cable side unprotected; in and out connectors identical | Accepted | Bulk capacitor and surge protection on the bus; keyed in and out connectors |
| B23 | Processor pin details | Accepted | Move the button off PA8; pull-down on PA14; reset on the header |
| B24 | Programming header at battery potential | Accepted | Firmware loading over CAN; header for bench use only |
| B25 | Temperature inputs unfiltered; two sensors for eight cells | Accepted | Capacitors on the inputs; consider a third cell sensor |
| B26 | Warning lights sit in reverse bias for life | Accepted | Series diode |
| B27 | Charge gauge has no data source on the board | Accepted | Gauge shows the state of charge sent by the main board |

## Comparison with published designs

Added 2026-12-04. Three published designs were read against ours: TI's application note on cell balancing with this monitor chip (SLUAA81A), the Libre Solar BMS C1 (an open-hardware 16-cell monitor board built on the same chip, schematic revision 0.4.2), and TI's 10 kW single-phase hybrid inverter reference design (TIDA-010938, design guide TIDUF64C).

### New findings

| ID | Finding | Source | Proposed change |
|---|---|---|---|
| B28 | The balancing transistors have no gate protection. TI's circuit puts a resistor in series with each gate and a Zener diode from gate to source. TI's reason: when the pack is short-circuited or the short is released, the sense filter holds the chip pin still while the cell terminal jumps, and the difference lands on the gate | SLUAA81A, figure 2-4 and section 2.2 | Add a 1 kΩ gate resistor and a gate-to-source Zener to each of the 8 balancing transistors. 16 small parts per board, about $0.30 |
| B29 | TI says FETs suit cells that balance near 4 V, and suggests ordinary (bipolar) transistors where balancing must work at lower cell voltages. Our cells balance at 3.4 to 3.5 V, which leaves 1.3 to 1.5 V of gate drive. This is the same weakness as B18, with a second way out | SLUAA81A, sections 2.2 and 2.4 | Keep the FET if a part specified at 1.2 V gate drive passes the bench test. Otherwise use a PNP transistor, which needs only 0.7 V, and accept a lower balancing current |
| S24 | The filter capacitors from the AC lines to earth add a standing leakage current of their own. TI keeps the total to 13.6 nF for this reason | TIDUF64C, section on Y capacitors | Set a limit on total capacitance to earth in the output filter, and count it in the leakage budget of S1 |

### Points that confirm findings already listed

- **S1, leakage.** TI gives up to 200 nF per kWp of array capacitance in wet weather, and builds its output stage so the array sees no switching-frequency or stepped voltage. It also splits the output inductor between both lines. Our revised neutral leg follows the same rule. For the 14.4 kWp array the system review assumed, the worst wet-weather figure is about 2.9 µF, which at 36 to 60 mA per µF is 100 to 170 mA of steady 50 Hz leakage. An ordinary 30 mA household protective switch ahead of the inverter would trip on that; the installation needs the type intended for solar inverters.
- **S4, grid relays.** TI measures voltage on both sides of the output relay so the inverter can match the grid before closing. The same two measurements are what the welded-contact check needs.
- **S5, pre-charge.** TI fits a relay with a pre-charge circuit at the battery input for the reason the review gave.
- **S11, rail capacitors.** TI's sizing rule gives our rail about 20 V of peak-to-peak 100 Hz ripple at 12 kW (TI designs for 44 V). Voltage ripple is not the limit; ripple current in the capacitors is, as S11 says.
- **S3, an independent way to open the pack.** The Libre Solar board has an output that blows a fuse at the pack positive if its switches fail shorted. Our equivalent is the breaker trip coil.
- **B11, wake path.** The Libre Solar board wakes the chip with a push button and has a dedicated wake signal to its processor. Ours has neither yet.
- **B19.** TI states that neighbouring cells cannot be balanced together in the chip's automatic mode.

### A second opinion on B6

The Libre Solar board keeps a separate sense lead to the first cell's negative terminal. It runs through the usual input resistor, with two diodes that hold the chip's lowest input close to ground. That is the arrangement we drew, plus a series resistor that limits the current if leads are swapped. B6 proposes removing the lead instead. Both work. Removing the lead is simpler and costs about 1 mV of accuracy on cell 1; keeping it with a resistor and two diodes costs three parts and keeps the accuracy. Decide when the fixes are applied.

### Cell stud torque

The supplier quoted 8 to 10 N·m. The EVE specification we hold does not give a torque. Search summaries of builder forum threads report welded M6 studs on these cells stripping or snapping at 8 N·m, and common practice of 4 to 6 N·m. The threads themselves could not be read (the forum blocks automated access), so this is second-hand. A snapped stud scraps a cell, and joint resistance changes little between 5 and 8 N·m. Proposed: tighten to 5 N·m unless the supplier confirms in writing that 8 to 10 N·m applies to the welded-stud version of the cell. (Settled later: EVE's specification gives 6 N·m maximum. See "Outside reviews".)

### Sources

- TI SLUAA81A, Cell Balancing With BQ769x2 Battery Monitors: https://www.ti.com/lit/pdf/sluaa81
- Libre Solar BMS C1: https://github.com/LibreSolar/bms-c1 and https://libre.solar/bms-c1/manual/
- TI TIDA-010938 design guide TIDUF64C: https://www.ti.com/lit/pdf/tiduf64

## Outside reviews: GPT and Gemini

Added 2026-12-04. Two outside models reviewed the same pack independently, then checked the findings above. Gemini was used in place of Kimi. Their full answers are in `outside-review-gpt.md` and `outside-review-gemini.md`.

### Where they agree with the earlier reviews

Both found, without seeing the earlier list: the missing battery disconnect and pre-charge (S3, S5), leakage from the 50 Hz neutral leg (S1), pulsed DC from a shorted output transistor (S2), the need for four grid contacts and a neutral-to-earth relay (S4), the safety loop's dependence on chip settings and its faults that fail closed (B8, B9, B10), the reversed-cell clamp exceeding the chip's limit (B4), the missing wake path (B11), overloaded battery-side capacitors (S6), no margin on the rail capacitors (S10, S11), a 380 V rail being too low on a high grid (S9), thin gate drive on the balancing transistors (B18), and a parts cost that is too low (S21).

### Claims checked against primary sources

| Claim | Checked against | Result |
|---|---|---|
| EVE gives 6 N·m as the maximum torque on the poles (GPT) | EVE specification PBRI-LF280K-D06-01 version C, table 7 | Confirmed. The supplier's 8 to 10 N·m is above the maker's limit. The design and parts list now say 5 N·m on dry threads |
| The 32-pin processor has no pins for a main crystal (both) | KiCad pin lists for the 32-pin and 48-pin versions | Confirmed. The 32-pin part has only the low-speed crystal pins. B17's "add a crystal" cannot be done on this package |
| The monitor chip's default over-voltage limit is about 4.35 V and its fault outputs are off by default (both) | Datasheet text read earlier | Consistent with B8 and B10 |
| The grid relay maker requires the coil voltage to be reduced after pull-in (Gemini) | Not checked; the datasheet could not be fetched | Treat as likely; verify when the relay is chosen |

The same EVE table gives 700 N as the maximum push on a pole, and recommends the poles as the place to measure cell temperature.

### New findings

| ID | Finding | From | Verdict and proposed change |
|---|---|---|---|
| S25 | Both reviewers would replace the three output legs and neutral leg with one inverter bridge feeding a common AC bus, with a relay per output and the grid relays on the same bus | Both | Owner's decision. See "Decision: the output stage" below |
| S26 | Outputs are rated in kW at a power factor of 1. At 0.8 the neutral carries 65 A RMS and 92 A peak, not 52 A, and each output's inductor and fuse is over its figure. The 6 kW leg draws 29 A at a low grid (207 V) against a 28 A inductor | Both | Accepted. Rate each output in kVA with a stated power factor and peak factor; rate inductors by saturation current with margin |
| S27 | The battery alone cannot give 12 kW of AC. Three 4 kW stages deliver 12 kW to the rail before output-stage loss, and at 80 V the pack current would be 157 to 167 A against a 160 A bar and the cells' standard rate of 140 A | Both | Accepted. State the battery-only rating (about 11.5 kW, less below 90 V), or size each stage for 4.3 kW |
| S28 | The solar strings feed the rail through the boost diodes whenever the sun is up, with everything switched off. The $0.50 discharge resistor cannot empty the rail (560 J at 500 V) in a safe time | Both | Accepted. A DC isolator switch on the solar inputs; a switched discharge resistor with a stated discharge time; the hardware over-voltage trip of S10 |
| S29 | Our own results show the phase shift going negative for +400 W at 117 V. Dead time reverses the control direction near zero power, so a simple controller would hunt | Both | Accepted. Add a second control variable or burst operation at light load, and simulate it |
| S30 | Simulation errors: switch resistance is 10 mΩ where the comment says 6 mΩ; the loss column includes battery resistance although the note says it does not; transistor capacitance is 3 to 4 times too low, so soft switching is overstated | Both | Accepted. Fix with the rework in S19 |
| S31 | Start-up is undefined: the rail-fed start-up supply is "optional", and nothing says how a pack that has tripped on low voltage is recharged | Gemini | Accepted. Make the start-up supply mandatory and write the start-up sequence |
| S32 | Nothing in hardware trips on pack over-current. The monitor chips' current inputs are grounded by design | GPT | Accepted. A latching comparator pair on the pack shunt that removes gate-drive power and opens the disconnect |
| S33 | Grid relay coils held at full voltage overheat | Gemini | Accepted pending the datasheet check. A coil driver that drops to holding voltage; it also saves about 2 W |
| S34 | 200 V battery-side transistors at 117 V have little room for the turn-off spike | Gemini | Partly accepted. Keep 200 V parts; require a measured peak below 160 V, or move to 250 V parts |
| S35 | Full-load loss is 0.7 to 1.3 kW. The $25 heatsink and fans cannot remove it | Gemini | Accepted. Thermal budget and realistic price, with S21 |
| B30 | The safety loop can never close: nothing joins loop-out to loop-return at the last module, and no end plug is in the parts list | Both | Accepted. An end plug for the last module that closes the loops through the end-of-line resistors of B9 and terminates the data bus |
| B31 | A reversed cell also drives 0.3 to 0.4 A through its balancing transistor's internal diode and the 8 Ω resistors, indefinitely and below the fuse rating | Both | Accepted. The whole harness must stay unplugged until checked, not only the chip. See the disagreement table |
| B32 | The clamp diodes on the sense inputs leak when hot and add millivolts of error, which matters on this cell's flat voltage curve | Gemini | Accepted. Remove the clamps if the harness plug of B31 is adopted |
| B33 | The settings list is incomplete. The cell map must be set to 0x807F for cells on inputs 1 to 7 and 16, the temperature inputs must be configured, and the processor must use the bus checksum | Both | Accepted. Add to the settings of B10 |
| B34 | The fault outputs drive at 1.8 V by default, three stacked transistors with 1.5 V thresholds are marginal, and the optocoupler's transfer ratio is not guaranteed | Both | Accepted. Replace Q2 to Q4 and the optocoupler with a logic gate and a solid-state relay per loop. This also implements B2 and B15 |
| B35 | The programming header's 3.3 V pin can back-feed the monitor chip's regulator | Gemini | Accepted. Series resistor so the pin only senses |
| B36 | D1 and D2 are named BAS21, which is a 3-pin part; the drawing uses a 2-pin footprint | GPT | Accepted. Name the exact 2-pin part |
| B37 | The 3.3 V rail has 3.4 µF in total; the processor maker asks for 4.7 µF plus 100 nF | GPT | Accepted, with B21 |
| B38 | If the ground-lead fuse opens, board ground rises above the chip's lowest input by more than its limit | Both | Accepted. No on-board fuse in the ground return (with B6); firmware supervises both supply leads |
| B39 | Thread-locking compound changes the clamp force at a given torque and can reach the contact face | Gemini | Done. Removed from the parts list; threads dry, paste on contact faces only, paint mark to show loosening |
| B40 | The temperature sensors sit beside 6.7 W of balancing heat and can read warm while a cell is below freezing | Both | Accepted, with B25. Keep the sensors on the poles, as EVE recommends, but away from the resistors, and stop balancing briefly before a cold-charge decision |

### Corrections to earlier findings

- **B17.** A crystal cannot be fitted to the 32-pin processor. Use the 48-pin version with a crystal, or a small oscillator module feeding the existing clock input pin.
- **B29.** A PNP transistor does not need a lower balancing current. About 14 mA of base current is available, enough to switch 0.45 A. Gemini's candidate (PBSS5240T) fits the same footprint. This closes B18.
- **B16.** The isolated CAN part on the drawing has basic insulation only. The wide-body version is needed between the battery and anything a person can touch.
- **Stud torque.** Settled at 5 N·m; see the table above.

### Where they disagree with our proposed fixes

| Topic | Our fix | GPT | Gemini | Verdict |
|---|---|---|---|---|
| Output stage (S1, S2, S17) | Keep three legs; fast neutral leg with inductor; hardware trip; no output relays | One bridge, relay per output, separate one-way charger, break-before-make transfer | One two-way bridge, relay per output, grid relays on the common bus | Owner's decision; Gemini's version recommended |
| Battery disconnect (S3) | Trip coil on the breaker | Two contactors | One contactor | Change to one contactor. A trip coil must be energised to act, so a broken wire defeats it. A contactor opens when its signal is lost. Keep the breaker for manual isolation |
| Reversed cell (B4, B31) | Warning lights and clamps on the board, plus an arming plug | Factory fixture, sealed modules | One keyed harness plug, checked with a separate test plug before mating | Adopt Gemini's. It removes 24 parts per board and the clamp leakage of B32 |
| Balancing | Keep, with a better transistor | Delete it; balance modules off-line | Keep, with PNP transistors | Keep. 280 Ah cells drift, and off-line balancing means opening the pack |
| Second monitor chip per module | Not proposed | Add one | Add a simple over-voltage protector | Only if this becomes a product for sale (S18) |
| Solar input (S10, S28) | 450 V limit or higher-rated capacitors | Buck-boost stages with contactors | Capacitors in series pairs for 630 V; isolator switch | Gemini's, if 9 panels per string are wanted. GPT's is safe but costly |
| Negative lead (B6) | One lead, tied to ground on the board | Two supervised leads | One lead, no fuse on the board | Unchanged: one lead, fused at the ring only |

Not adopted from Gemini: removing the bypass diodes (the boost diode still feeds the rail, so nothing is gained), and string fuses (not needed with one string per input).

### Cost

| Estimate | Parts cost excluding cells |
|---|---|
| Original parts list | $983 |
| After the first two reviews (rough) | $1,350 to $1,500 |
| Gemini, line by line with part numbers | $1,759, or about $1,666 for a personal build with 450 V strings |
| GPT, revision B | $6,971 (range $5,212 to $10,077) |
| Revision B parts list, as applied | $1,566 |
| The same list after the simulations and the battery board layout | $1,545 |

GPT's figure includes two battery contactors, a second monitor chip per module, contactors and insulation monitoring on each solar input, and a separate charger. Its spreadsheet was not supplied, so the lines cannot be checked.

The Revision B list uses Gemini's prices for most lines. It is about $190 lower than Gemini's total because this personal build leaves out the metal battery enclosure, the heat barriers and the string fuses, and uses a lower-cost earth-leakage sensor and battery switch.

### Decision: the output stage

**As designed, with fixes S1 and S2.** Three output legs and a fast neutral leg with its own inductor: 10 transistors, 4 inductors, 5 gate drivers, no output relays. The grid connects to output 3 only, so the grid can pass at most 6 kW and outputs 1 and 2 are always fed through the inverter. A shed output is not electrically dead.

**As both reviewers propose (Gemini's version).** One bridge of the type TI's reference design uses, rated 12 kVA: 10 transistors, 2 inductors, 3 gate drivers, 3 output relays. Grid relays sit on the common bus, so all 63 A can pass to any output and the inverter charges or assists alongside. A shed output is disconnected by a contact. Leakage behaviour is the well-documented kind.

Cost is about the same: Gemini puts the bridge at $22 less and the relays at $26 more.

What the change gives up: outputs 1 and 2 would no longer be fed through the inverter at all times, so they would see a break of 10 to 20 ms when the grid fails, as output 3 already does. Each output would lose its own electronic current limit; an overloaded output would be shed by its relay.

Recommendation: change. Software still decides what to shed; a relay carries it out.

The owner chose the single bridge. See "Owner's decisions" at the top.
