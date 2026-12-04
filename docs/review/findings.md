# Review findings and proposed changes

Two independent red-team reviews were run on 2026-12-04. The full reports are in `red-team-system.md` and `red-team-battery-module.md`. This file gives the designer's verdict on each finding and the change proposed.

Nothing here has been applied to the design yet. The changes wait for the owner's approval, and for any further outside reviews.

## Summary

- 50 findings: 23 at system level (S1 to S23) and 27 on the battery module board (B1 to B27).
- All but a handful are accepted. None is rejected outright; a few get a different fix from the one the reviewer suggested.
- The design's main ideas survive: software load shedding, three in-step outputs on a shared neutral leg, the isolated battery stage, and the bolt-on battery board.
- Three earlier claims do not survive: "no pre-charge circuit", "the battery stage is the battery disconnect", and "two grid relays are enough".
- Estimated parts cost rises from about $983 to roughly $1,350 to $1,500, excluding cells. Most of the rise is transformers and inductors that were priced too low; the added safety parts are about $120.

## Changes that reverse or limit an earlier decision

| Earlier decision | What changes | Why |
|---|---|---|
| No battery disconnect | The battery breaker gets a trip coil driven by the safety loop, and each battery stage gets its own fuse | A partial fault on the battery side draws less than the 200 A main fuse needs, and the battery boards had no way to open the circuit (S3, S14, B3) |
| No pre-charge | A resistor with a small relay charges the battery-side capacitors before the breaker closes | Connecting the pack directly gives a surge of 2,000 to 4,000 A (S5) |
| Two grid relays | Four relay contacts, two in live and two in neutral, plus a relay that bonds neutral to earth off-grid | A single welded contact must not be able to back-feed the grid (S4) |
| Neutral leg switches at 50 Hz | The neutral leg gets an inductor and fast transistors and moves gradually | A 50 Hz snap puts a 380 to 470 V step on the solar array 100 times a second and drives leakage current to earth (S1) |
| Solar input 500 V maximum | Either strings limited to 450 V open-circuit, or higher-rated rail capacitors | 500 V capacitors have no margin at 500 V (S10). Owner's choice |
| Rail follows the battery, 380 to 470 V | Still follows, but never below about 415 V while the grid is connected, and never below what the solar strings need | 380 V is below what a high grid needs (S9) |
| One safety loop | Two loops, charge-permit and discharge-permit, on an 8-wire cable | One loop makes a full or cold battery cut the house off (B2) |
| Reversed-cell protection by clamp and light | Add an arming plug: the monitor chip is connected only after every warning light is dark | The clamp does not keep the chip within its limit, and it switches on the balancer of the cell below (B4, B5, B7) |
| Separate sense and supply leads at the negative end | One lead at the negative end, with the chip's lowest input tied to ground on the board as the datasheet requires | The datasheet forbids arbitrary connection order otherwise (B6) |

Software load shedding with no output relays stays. With a hardware trip that stops all switching, a failed output transistor leaves no path for DC to reach a load (S2).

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

## Questions for the owner

1. Approve the changes above as a batch?
2. Solar strings: 8 panels (450 V limit), or 9 panels with higher-rated capacitors?
3. Which country will this be installed in, and is it a personal build or a product for sale? The grid rules and the amount of certification work depend on it.
