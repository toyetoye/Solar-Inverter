# Outside review: Gemini

Received 2026-12-04. Reformatted for reading; the wording is the reviewer's. Lines in bold italics are the owner's follow-up prompts. The designer's verdict on each point is in `findings.md`.

---

1. **No battery disconnect contactor and no pre-charge circuit**
* **Severity:** critical
* **Where:** Section 1 ("Power stages", "Battery"), Section 4 (`Bulk capacitor, battery side`: 12 × 470 µF 160 V; `Main supply, battery-fed`: 40 W flyback; `DC breaker`: 250 A; `Main battery fuse`: 200 A; `Reverse-polarity indicator`).
* **What is wrong and why:** Using the DAB stages as the sole battery disconnect fails both operationally and on single-fault safety:
* *Destructive turn-on inrush:* The battery bus connects directly to `12 × 470 µF = 5,640 µF` with zero pre-charge. A 32S EVE LF280K pack (`32 × 0.25 mΩ = 8 mΩ` cells plus ~4–7 mΩ links/cables ≈ 12–15 mΩ total) switched onto discharged capacitors at 110 V drives a resistance-limited peak of `110 V / 0.015 Ω = 7.3 kA` (still ~5.8 kA even with 2 µH loop inductance: $110\sqrt{5.64\text{ mF} / 2\ \mu\text{H}}$). Closing the 250 A DC breaker will weld its contacts, pop the 200 A main fuse, or rupture the electrolytic capacitors.
* *Unstoppable parasitic deep discharge:* Stopping DAB PWM does not disconnect the 40 W `Main supply, battery-fed` flyback, bulk capacitor leakage, or a leaky/shorted battery-side MOSFET. Once a cell hits 2.5 V UV cutoff, continuous parasitic draw will discharge the pack below 1.0 V/cell, causing copper dissolution and internal short-circuit fire risk upon recharge.
* *Single-fault failure & reverse polarity:* A single failed-short battery-side MOSFET or gate-driver latch-up puts a shoot-through short across a 28.7 kWh pack (`117 V / 0.010 Ω ≈ 11.7 kA` prospective short-circuit current). Connecting the pack backwards forward-biases all 24 battery-side MOSFET body diodes and reverse-biases all 12 electrolytics simultaneously; a `$0.20` red LED does not prevent closing the breaker into a dead short. This blocks IEC 62619 compliance, which requires an independent physical disconnect capable of interrupting charge and discharge under single-fault conditions.

* **Suggested fix:** Add a dedicated pack-level DC contactor (200 A+ continuous, ≥ 150 V DC break rating, e.g., Kilovac/Hongfa HFE82V class) wired directly in series with the hardware safety loop (hard-wired coil cutoff independent of both MCUs), plus a pre-charge relay and resistor (e.g., 33–47 Ω, 50 W pulse-rated, limiting inrush to ~2.5–3.5 A and pre-charging 5.6 mF in ~1 s) and a reverse-polarity lockout blocking contactor closure if `V_bat` is negative.
* **Confidence:** high.

2. **Topology conflict: 50 Hz switching shared neutral leg combined with non-isolated PV inputs and grid connection**
* **Severity:** critical
* **Where:** Section 1 ("Output stage", "Grid connection", "Protection that does not depend on software"), Section 4 (`IGBT, shared neutral leg`, `Solar inputs`, `Earth-leakage sensor`).
* **What is wrong and why:** A shared neutral leg switching at 50 Hz clamps the AC Neutral terminal alternately to `DC-` (0 V) and `DC+` (+380 to +470 V) every 10 ms. Because Grid Neutral (and off-grid N-PE bonded Neutral) is tied to Protective Earth (PE), the entire DC rail—and both non-isolated PV strings referenced to `DC-`—is forced to jump by 380–470 V relative to Earth at every 50 Hz zero crossing. For a ~10 kW PV array, array-to-frame capacitance is typically 0.5–1.5 µF. Even the 50 Hz fundamental of a 420 Vpp square wave (`~190 V RMS`) drives `190 V / 3,183 Ω ≈ 60 mA` across 1 µF, while the steep switching edges (`I = C × dV/dt`) inject multi-ampere 100 Hz common-mode spikes directly into Earth. This will immediately trip the required IEC 62109-2 residual current monitor (30 mA sudden-change / 300 mA continuous limit) and external Type A/B RCDs, and makes safe off-grid N-PE bonding impossible without shorting the PV bus to Earth.
* **Suggested fix:** Abandon the 50 Hz hard-switched neutral leg with non-isolated PV. Either (a) adopt a split-bus half-bridge inverter architecture (±380–400 V DC bus, ~760–800 V total) where Neutral is solidly tied to the DC midpoint (keeping PV-to-Earth voltage DC-quiet), (b) isolate the PV boost stages with high-frequency transformers, or (c) use a true transformerless low-leakage topology (such as doubly-grounded / flying-capacitor / neutral-clamped) rather than a 50 Hz square-wave neutral leg.
* **Confidence:** high.

3. **Load shedding by stopping PWM with no output relays**
* **Severity:** critical
* **Where:** Section 1 ("Load shedding"), Section 4 (`Output legs`, `Output fuse with holder`).
* **What is wrong and why:** Leaving a "shed" output permanently wired to the DC rail through IGBT antiparallel diodes, filter inductors, and the active 50 Hz neutral leg creates severe shock and fire hazards:
* *Single-fault IGBT short destroys loads without blowing the fuse:* If either IGBT in a shed leg (e.g., Leg 2, 3.5 kW) fails short while the other stays off, there is no shoot-through to clear the upstream rail. Instead, the shed output is permanently clamped to `DC+` or `DC-` while the shared neutral leg switches at 50 Hz, applying a **380–470 V half-wave square wave** (`~210 V DC` average, `~297 V RMS` at 420 V rail) directly across connected refrigerators, compressors, or electronics. A 200 W appliance or transformer saturates on the 210 V DC component and catches fire long before a 12 A, 16 A, or 32 A output fuse blows.
* *Live hazardous voltage while "off":* Even without a fault, the shed live terminal floats on the 380–470 V rail via EMI Y-capacitors, voltage-sensing dividers, and IGBT leakage, presenting a shock hazard on circuits the user interface reports as shed/off. This fails IEC 62109-1 and IEC 62477-1 abnormal-operation and disconnection requirements.

* **Suggested fix:** Add a dedicated electromechanical relay (or double-pole contactor for high-current circuits) in series with every sheddable output so a shed circuit is physically disconnected and a failed-short IGBT can be isolated from loads.
* **Confidence:** high.

4. **Grid interface is missing neutral relays, contradicts the 63 A rating, and omits relay coil economizing**
* **Severity:** critical
* **Where:** Section 1 ("Ratings", "Grid connection"), Section 4 (`Grid relay`: Qty 2, Hongfa HF167F; `Filter inductor, 6 kW leg`: 28 A; `Output fuse with holder`: 32 A).
* **What is wrong and why:**
* *Single-pole grid disconnect blocks certification:* Two series `HF167F` relays disconnect only one conductor (Live). For a non-isolated single-phase PV inverter, IEC 62109-2 (Clause 4.8.3.5) and grid codes (VDE-AR-N 4105, G99, etc.) require redundant series disconnection on **both Live and Neutral** (4 relay contacts total), plus automated pre-close contact-weld self-testing (not present).
* *63 A grid rating is arithmetically impossible:* `63 A × 230 V = 14.5 kW`. Connecting the grid only to the 6 kW output leg puts the grid behind a **32 A output fuse** and a **28 A (6.4 kW) filter inductor**. Even ignoring the 32 A fuse, if Output 1 (2.5 kW) and Output 2 (3.5 kW) run at full load (6.0 kW combined) via the DC rail, the 6 kW rectifier leg is 100% saturated—leaving **0 W** to charge the battery and zero ability to pass 63 A to Output 1 or 2. Moreover, loads wired to Output 3 stay live on grid even when Output 3 is supposedly "shed".
* *Relay coil burnout:* The Hongfa `HF167F` datasheet specifies applying 100% rated coil voltage for 100 ms, then reducing to 50–60% holding voltage at 85 °C, explicitly warning that continuous full coil voltage overheats and burns the coil. No coil-holding PWM/economizer circuit is included.

* **Suggested fix:** Use 4 grid relays (2 series on L, 2 series on N) with auxiliary/voltage-sense weld detection and a PWM coil economizer. Separate the AC grid-transfer/bypass path (rated 63 A) from the bidirectional inverter/charger stage and the 3 sheddable load relays, so grid bypass powers all loads cleanly while the inverter charges/assists in parallel.
* **Confidence:** high.

5. **Battery module safety loop is permanently open-circuit, inverted in polarity, and not independent of software**
* **Severity:** critical
* **Where:** Section 2 (`U1.31 (DCHG)`, `U1.32 (DDSG)`, `Q2`, `Q3`, `Q4`, `U3`, `R9`–`R12`, `JP1`, `J1.5/6`, `J2.5/6`; nets `DCHG`, `DDSG`, `LOOP_A`, `LOOP_B`, `LOOP_RTN`, `LOOP_K1`–`K3`).
* **What is wrong and why:**
* *Missing loopback (permanently open):* `LOOP_A (J1.5)` enters `U3.4` and exits `U3.3` to `LOOP_B (J2.5)`, while `LOOP_RTN` runs straight from `J1.6` to `J2.6`. End-of-line jumper `JP1` connects only `R13 (120 Ω)` to `CANL`. Nothing connects `LOOP_B` to `LOOP_RTN` on Module 4, and no loopback plug exists in the BOM, so the safety loop can never close.
* *Wrong default state & inverted polarity on `BQ7695202`:* Per the TI BQ76952 TRM (SLUUBY2B), factory `BQ7695202` OTP enables `REG0`/`REG1 = 3.3 V` and `I2C+CRC`, **not** `DCHG`/`DDSG` or LFP thresholds. By default, `DCHG` and `DDSG` pins are **disabled** (`PIN_FXN = 00`), and cell overvoltage (`COV`) defaults to **4.3 V (NMC)**—far above the 3.65 V LFP limit. If `U2` must configure `U1` over I2C at boot, `U1` is **not** an independent protection layer. Even once enabled, `DCHG`/`DDSG` default to **active-HIGH = fault/disabled** (`OPT5 = 0`), **tri-state high** (`OPT1 = 0`, cannot drive `Q2`/`Q3` against 100 kΩ pulldowns `R10`/`R11`), and **1.8 V `REG18` level** (`OPT3 = 0`).
* *Marginal gate drive & optocoupler CTR:* `BSS138` has $V_{GS(th)}$ up to 1.5 V; stacking three (`Q2`, `Q3`, `Q4`) in series with 1.8 V drive fails to saturate `Q2`/`Q3`. `U3` (`LTV-817S`) LED current via `R9 = 330 Ω` is `(3.3 - 1.2) / 330 = 6.4 mA`; with unbinned minimum CTR of 50% (falling to ~25% hot/aged), guaranteed loop current is below 1.6 mA across 4 polarity-sensitive phototransistors in series (`4 × V_CE(sat) ≈ 0.8–1.6 V`).
* *Unsafe single-fault mode:* A single shorted `Q2`, `Q3`, `Q4`, or `U3` (or wire short between `LOOP_A` and `LOOP_RTN`) forces the loop falsely closed during a battery fault.

* **Suggested fix:** Program custom production OTP into every `BQ76952` (setting LFP COV/CUV/OTC/UTC thresholds and configuring `DCHG`/`DDSG` as active-LOW = fault, active-drive `OPT1 = 1`, `REG1 = 3.3 V` `OPT3 = 1`). Replace the 3-high stacked `BSS138` chain with a proper low-threshold logic AND gate (or parallel pull-down open-drain fault inhibits) driving a bidirectional photo-MOSFET SSR (e.g., TLP241A/CPC1017N) or use a pulsed/AC heartbeat safety loop so shorted transistors/wires fail safe. Add a second end-of-line solder jumper (or keyed termination plug) tying `LOOP_B` to `LOOP_RTN` on Module 4.
* **Confidence:** high.

6. **External cell-balancing circuit (`Q110`–`Q180`) will fail to saturate, overheat, and under-balance**
* **Severity:** critical
* **Where:** Section 2 (`Q110`–`Q180`: `AO3401A`, `R100`–`R180`: 100 Ω, `R112`/`R113`–`R182`/`R183`: 16 Ω 2 W; nets `VC0`–`VC16`, `B0`–`B8`, `BAL1`–`BAL8`), Section 4 (`Balancing transistor`: SSM3J328R).
* **What is wrong and why:**
* *Part mismatch & insufficient gate voltage:* The BOM names Toshiba `SSM3J328R`, but the schematic/netlist populates `AO3401A`. Per the `AO3401A` datasheet, $V_{GS(th)}$ ranges up to **-1.3 V** (at 250 µA) and $R_{DS(on)}$ is only guaranteed down to **$V_{GS} = -2.5\ \text{V}$** (85 mΩ max). With `R100`–`R180 = 100 Ω` and BQ76952's internal balancing resistance $R_{CB} \approx 25\text{–}40\ \Omega$, the voltage developed across `R1n0` at 3.2–3.45 V cell voltage is only $V_{cell} \times 100 / (200 + R_{CB}) = \mathbf{1.33\text{ to }1.50\ \text{V}}$ (and even lower for Cell 8 on `VC16`, which also carries internal BQ76952 bias current per TI SLUAA81 / E2E guidance). Neither `AO3401A` nor `SSM3J328R` (rated at -1.5 V) is guaranteed to saturate at 1.33 V. `Q110`–`Q180` will either fail to turn on or sit in the linear region dissipating ~0.35 W in a SOT-23 package.
* *Understated thermal load:* `R112 || R113 = 8 Ω`. At top-of-charge LFP balancing (3.65 V), current is `3.65 V / 8 Ω = 0.456 A` and dissipation is `3.65² / 8 = 1.67 W` per cell. Four non-adjacent cells balancing concurrently dissipate **6.66 W** (not 5.5 W) inside a closed polycarbonate cover directly over the cells and adjacent to `TH1`–`TH3`.
* *Inadequate balancing rate:* With odd/even alternation and ADC scan pauses, ~0.45 A peak yields ~0.2 A average—requiring ~140 hours to correct a 10% (28 Ah) imbalance on 280 Ah cells.

* **Suggested fix:** Use PNP BJTs (per TI App Note SLUAA81 Section 2.4, e.g., 1 A low-$V_{CE(sat)}$ PNP like PBSS5240T / FMMT718, which turn on hard at `V_BE ≈ 0.7 V` with zero 1.3 V threshold risk), or use a dedicated two-stage drive / active balancer. Reduce `R180` per TI SLUAA81 if keeping single-stage drive on `VC16`, and thermally isolate/ventilate balancing resistors away from the NTCs and cells.
* **Confidence:** high.

7. **Reversed-cell protection continuously discharges a reversed cell through P-FET body diodes and fails to protect `U1**`
* **Severity:** critical
* **Where:** Section 2 (`Q110`–`Q180`, `D111`–`D181`, `D112`–`D182`, `D190`, `F100`–`F180`, `R100`–`R180`, `R112`/`R113`–`R182`/`R183`).
* **What is wrong and why:**
* *Continuous unfused discharge through `Q1n0` body diode:* `Q1n0` Source is on `B(n)` and Drain is on `BAL(n)` through `8 Ω` to `B(n-1)`. If Cell $n$ is inserted backwards (`B(n-1)` is 3.3–3.65 V above `B(n)`), `Q1n0`'s Drain-to-Source body diode is **forward-biased**, driving `(3.3 - 0.7) / 8 Ω = 0.325 A` (0.37 A at 3.65 V) continuously. This will never blow the 1 A fuses (`F100`–`F180`), heating the board indefinitely and draining the cell to 0.7 V (permanently damaging it).
* *`BAT54WS` fails BQ76952's -0.3 V limit:* Reversed-cell clamp current through `R1n0 + R1(n-1)0 = 200 Ω` is `(3.3 - 0.4) / 200 = 14.5 mA`. At 10–15 mA, `BAT54WS` forward drop is **0.35–0.45 V** at 25 °C (max 0.40 V at 10 mA, 0.50 V at 30 mA; higher when cold), exceeding BQ76952's `-0.3 V` absolute maximum differential rating. Reversing Cell 1 additionally pulls `B1` to `-3.3 V` below `VSS (GND)` (because `J191` ties `GND` to the `S0` stud), pulling `VC1` below `VSS - 0.3 V` and forward-biasing `U1`'s substrate diodes.
* *Schottky reverse leakage ruins LFP accuracy:* At 85–110 °C (next to 6.7 W balancing resistors), `BAT54WS` reverse leakage climbs from 2 µA to 50–200+ µA, producing 10–40 mV error across `200 Ω`—unacceptable on LFP's flat ~50 mV SOC plateau.

* **Suggested fix:** Prevent reversed-cell installation mechanically and procedurally (keyed cell fixtures, mandatory polarity check with a multimeter before bolting the busbars/board, and a separate pluggable sense harness plugged in only after verifying cell voltages). Remove `D112`–`D182` Schottkys from the precision sense nodes (or use ultra-low-leakage silicon diodes only where needed) and put a blocking diode in series with the balancing resistor if reverse-cell tolerance on the PCB is still desired (accepting the ~0.7 V drop).
* **Confidence:** high.

8. **Module board is permanently bricked if `BQ7695202` enters SHUTDOWN mode**
* **Severity:** critical
* **Where:** Section 2 (`U1.22 (TS2)` unconnected; `U1.41 (LD)` tied to `GND`; `SW1` connected to `U2.18 (PA8)`).
* **What is wrong and why:** Per the TI BQ76952 datasheet/TRM, once the monitor enters SHUTDOWN mode (via `RST_SHUT` held high greater than 1 s, cell-undervoltage shutdown, or command), `REG1 (+3V3)` turns off—killing `U2` and rendering `SW1` useless. The only ways to wake `BQ76952` from SHUTDOWN are pulling `TS2` low or raising `LD` above ~1.1 V. Here `TS2` is unconnected and `LD` is hard-shorted to `GND`, leaving zero wake path short of physically unbolting the module power lead `J190`.
* **Suggested fix:** Wire a wake-up circuit to `U1.22 (TS2)` (either routing `SW1` via a diode/10 kΩ network to pull `TS2` low for manual wake, plus an optocoupler from the inverter's `+5V_BUS` so the main unit can wake sleeping/shut-down modules over the data cable).
* **Confidence:** high.

9. **Battery-side bulk capacitors are overloaded by ~3× on ripple current and mis-modelled in simulation**
* **Severity:** critical
* **Where:** Section 3 (`dab.cir.tmpl`: `Resr cy 0 5m`; Results table: `Input capacitor ripple RMS = 23.8 A`), Section 4 (`Bulk capacitor, battery side`: 12 × 470 µF 160 V, `$0.90`).
* **What is wrong and why:** The simulation reports **23.8 A RMS** capacitor ripple per 4 kW stage at 80 V across 4 parallel `470 µF 160 V` electrolytics (`1,880 µF`), which is **5.95 A RMS per capacitor**. Typical `$0.90`, `470 µF 160 V` 105 °C electrolytics are rated for only **1.5–2.5 A RMS** at 50 kHz. Furthermore, `dab.cir.tmpl` assumes `Resr = 5 mΩ` for 4 caps in parallel (`20 mΩ` per cap!), whereas real `470 µF 160 V` electrolytics have ~150–300 mΩ ESR (`40–75 mΩ` for 4 in parallel). At `50 mΩ`, capacitor dissipation is `23.8² × 0.05 = 28.3 W` (~7 W per capacitor)—causing rapid electrolyte boil-out and venting.
* **Suggested fix:** Parallel high-current polypropylene film capacitors (e.g., 40–100 µF, 200 V DC-link film per stage) right at the battery-side MOSFET bridges to absorb the 50 kHz HF ripple current, leaving electrolytics only for low-frequency bulk/100 Hz buffering, and re-simulate using real datasheet ESR values (~50 mΩ for electrolytics, ~2 mΩ for film). Also interleave the 3 DAB stages by 120° (60° effective on ripple) when all three run.
* **Confidence:** high.

10. **DC rail (`380–470 V`, `500 V` max) has zero voltage derating on `500 V` electrolytics, exceeds ripple ratings, and clips on high grid at `380 V**`
* **Severity:** critical
* **Where:** Section 1 ("Ratings", "Power stages"), Section 4 (`Rail`: 8 × 560 µF 500 V electrolytic; `Solar inputs`: 500 V max $V_{OC}$, `Bypass diode`: 600 V 30 A).
* **What is wrong and why:**
* *Overvoltage on 500 V caps:* At 12 kW single-phase 50 Hz, 100 Hz ripple across `8 × 560 µF = 4,480 µF` is $\Delta V_{pp} = 12,000 / (2\pi \cdot 50 \cdot 0.00448 \cdot V_{dc}) = 8,526 / V_{dc}$. At `470 V`, steady-state ripple is **18.1 Vpp** (peaking at **479 V**). Any sudden 6–12 kW load dump overshoots past **500 V**. Worse, the solar `Bypass diode` clamps the 500 V caps directly to any cold-morning PV string approaching 500 V $V_{OC}$, giving 0% voltage derating (standard reliability requires keeping 500 V electrolytics below ~440–450 V steady-state).
* *Ripple current overload:* The 100 Hz pulsating current alone at 12 kW / 380 V is $I_{rms,100Hz} = 12,000 / (\sqrt{2} \times 380) = \mathbf{22.3\ \text{A RMS}}$ (`2.8 A/cap`). Combined in quadrature with HF ripple from 3 inverter legs, 3 DABs, and 2 boosts (~15–25 A RMS), each cap sees **3.4–4.1 A RMS** vs ~2.0–2.6 A typical 105 °C rating for a `560 µF 500 V` snap-in capacitor.
* *Clipping at 380 V rail:* At 380 V average, 100 Hz ripple (`22.4 Vpp`) pulls the trough down to **368.8 V**. A high grid (`230 V + 10% = 253 V RMS`) peaks at **357.8 V**; adding `0.7 mH` inductor drop (~8 V at 26 A), two IGBT $V_{CE(sat)}$ drops (~4 V), and dead-time/control headroom (~10–15 V) requires **385–395 V minimum** at the ripple trough (~400 V average). The 380 V floor will clip AC waveforms and lose active-rectifier control.

* **Suggested fix:** Raise the rail capacitor bank rating to ≥ 550–600 V (e.g., two 300–350 V caps in series with balancing resistors, or series-parallel bank sized for ≥ 35 A RMS ripple), clamp normal operating rail to **400–450 V** (or raise cap voltage and lower PV string max $V_{OC}$ to 450 V), and add an active overvoltage clamp/crowbar or fast bus-voltage dump protection for load dumps.
* **Confidence:** high.

11. **`STM32G0B1KBT6` (`U2`) lacks an external crystal for CAN, and `BQ7695202` defaults to I2C-with-CRC**
* **Severity:** major
* **Where:** Section 2 (`U2`: `STM32G0B1KBT6`, `U4`: `ISO1050DUB`, `U1`: `BQ7695202`).
* **What is wrong and why:** The battery module board has no external crystal (HSE). ISO 11898-2 CAN requires clock tolerance within ±0.5% to ±1.0% across operating temperature; `STM32G0B1`'s internal `HSI16` oscillator is only ±1% at 25 °C and drifts ±2–3% across -20 °C to +85 °C (exacerbated by 6.7 W of on-board balancing heat). This will cause intermittent CAN error frames and bus-off dropouts. Additionally, the `BQ7695202` variant ships with **I2C CRC enabled** by default (per SLUSE13B Device Comparison Table); standard I2C transfers without CRC bytes will fail.
* **Suggested fix:** Add an 8 or 16 MHz crystal (±30–50 ppm) with load capacitors on `U2` (moving `SW1`/LEDs if needed to free `PF0`/`PF1` oscillator pins on LQFP-32) and document CRC-enabled I2C framing in firmware requirements.
* **Confidence:** high.

12. **Reinforced insulation violations on the display link, SWD header, and 117 V battery pack**
* **Severity:** major
* **Where:** Section 1 ("Battery"), Section 2 ("To verify before ordering boards" item 6, `J3`, `U4`: `ISO1050DUB`), Section 4 (`Isolated CAN transceiver, display link`: `$1.20`; `Main supply, battery-fed`; `Power transformer, 4 kW`).
* **What is wrong and why:** While a single unlinked module is ~26 V, linking 4 modules in series puts the pack at **80–117 V DC**, which exceeds the 60 V DC SELV/DVC-A touch-safe limit under IEC 62109-1 and IEC 62477-1.
* `ISO1050DUB` (8-pin SOP) carries **Basic insulation only** (TI explicitly restricts TÜV/CQC reinforced insulation certification to the 16-pin wide-body `ISO1050DW`). Using a `$1.20` basic-insulated transceiver between the hazardous-live battery domain and the user-accessible 10.1-inch ESP32-P4 touch display violates reinforced insulation requirements.
* Advising engineers to program `J3` (SWD) with "a laptop running on its own battery" exposes the user to **+87 to +117 V DC** on Module 4's unisolated laptop chassis. Furthermore, `J3.4 (+3V3)` connects directly to `U1.35 (REG1)`; per TI's TRM, back-powering `REG1` from an external programmer can overdrive and damage `U1`.

* **Suggested fix:** Use a certified **reinforced-insulation** CAN transceiver (e.g., `ISO1050DW` or `ISO1042DWV` with ≥ 8 mm creepage/clearance) and reinforced isolated DC/DC supply for the display link. Mandate an isolated SWD debug probe (e.g., Si86xx/ADuM3160 + isolated supply) or disconnect module power jumpers before programming, and put a Schottky OR-ing diode or remove `J3.4` power-sourcing so `REG1` cannot be back-driven.
* **Confidence:** high.

13. **Fusing the module ground return (`F191`) creates a single-fault `U1` destruction path**
* **Severity:** major
* **Where:** Section 2 (`F191`, `J191`, `D190`, `F100`, `J100`, `R100`; nets `PWR_N`, `GND`, `SENSE0`, `B0`, `VC0`).
* **What is wrong and why:** Placing a separate 1 A fuse (`F191`) in the module `GND` return (`P-`) means if `F191` opens while `F190` (`P+`) remains intact, board `GND` (`U1.17 VSS`) floats positive toward `VTOP` (+29 V) until `D190` (`BAT54WS`) clamps `GND` ~0.4 V above `B0`. That forces `VC0` to `-0.4 V` relative to `VSS`, violating BQ76952's `-0.3 V` abs max rating and risking latch-up/damage to `U1`. The designer's justification ("a few millivolts wrong" if supply current shares `S0`) fails arithmetic: `25 mA` through a 15 cm 20 AWG lead (`~5 mΩ`) is **0.125 mV**, negligible compared to BQ76952's ±10 mV ADC accuracy.
* **Suggested fix:** Eliminate `F191` and the split `GND`/`B0` return; tie `U1.17 (VSS)` and `R100` to a single star reference connected to Cell 1 negative (`S0`), with a single properly sized fuse on the positive supply (`F190`) and sense lines (`F110`–`F180`).
* **Confidence:** high.

14. **Thermal design, battery current rating, 200 V MOSFETs, output inductors, and output fuses are all undersized**
* **Severity:** major
* **Where:** Section 1 ("Ratings", "Cell terminals"), Section 3 (Results), Section 4 (`Heatsink`, `Fan`, `MOSFET, battery side`, `IGBT, shared neutral leg`, `Filter inductor`, `Output fuse with holder`).
* **What is wrong and why:**
* *Battery current & cell rating:* At 12 kW AC output and ~90% battery-to-AC efficiency (DAB alone loses 543 W conduction at 80 V before switching/core/inverter losses), battery input power is **13.3 kW**, drawing **167 A** at 80 V (not 150 A). That exceeds the EVE LF280K's 0.5C (`140 A`) standard continuous charge/cycle-life rating (and note: 32S LFP nominal is `32 × 3.2 V = 102.4 V`, not 96 V).
* *200 V battery MOSFET margin:* At 117 V max battery voltage and 81 A peak (150+ A fault), 50–100 nH stray bus inductance at `1 A/ns` generates 50–100 V turn-off spikes (`167–217 V`), pushing 200 V `IRFP4668`-class MOSFETs into repetitive avalanche or destruction.
* *Thermal rejection:* Full-load losses (3 × DAB ~650 W + inverter legs ~300 W + solar boosts ~200 W + magnetics ~150 W) total **1.0–1.3 kW**. Keeping heatsink temperature below 85 °C at 40 °C ambient requires `R_thSA` below `0.045 °C/W`—impossible with a single `$18` extrusion and two `$3.50` 92 mm fans.
* *Output inductors, neutral leg, and fuses at real power factor:* Household AC compressors and fridges operate at PF ≈ 0.8 (plus 3–5× startup inrush). At PF 0.8, 12 kW draws **65.2 A RMS / 92.2 A peak** through the shared neutral leg (not 52 A). Per leg at PF 0.8: 6 kW = **32.6 A RMS / 46 A peak** (saturates 28 A inductor and blows 32 A fuse); 3.5 kW = **19.0 A RMS / 27 A peak** (saturates 16 A inductor and blows 16 A fuse); 2.5 kW = **13.6 A RMS / 19 A peak** (saturates 12 A inductor and blows 12 A fuse). Even at PF 1.0, peak sinusoidal currents (`36.9 A`, `21.5 A`, `15.4 A`) plus PWM ripple saturate the inductors if "28 A / 16 A / 12 A" are saturation rather than RMS ratings.

* **Suggested fix:** Rate the inverter explicitly in **kVA** (e.g., 12 kVA / 10 kW at PF 0.83), upsize inductors for ≥ 1.5× peak current saturation headroom, upsize output fuses/breakers for PF 0.8 continuous + motor inrush, move battery-side MOSFETs to **250 V** (or add tight laminated busbars + RC snubbers verified below 160 V peak), and size a bonded-fin/skived forced-air tunnel heatsink with high-static-pressure 120 mm fans rated for 1.3 kW dissipation.
* **Confidence:** high.

15. **DAB simulation hides ZVS loss, light-load control reversal, transformer flux walking, and 100 Hz rail ripple**
* **Severity:** major
* **Where:** Section 3 (`dab.cir.tmpl`, Results tables), Section 4 (`Series film capacitor set`, `Stage current transformer`).
* **What is wrong and why:**
* *Unrealistic switch capacitance:* `C5`–`C8 = 150 pF` underestimates the effective time-related output capacitance $C_{o(tr)}$ of a 650 V 80 mΩ superjunction MOSFET (~400–600 pF) by 3–4×, and linear `C1`–`C4 = 1.6 nF` ignores the large low-$V_{DS}$ capacitance spike of two parallel 200 V MOSFETs. ZVS will be lost at much higher load (~1–1.5 kW) than the model claims, adding heavy switching and reverse-recovery losses.
* *Control reversal at light load:* In both tables, `117 V / 400 W discharge` requires a **negative phase shift (`-1.0°` and `-1.2°`)** because the `200 ns` (`3.6°`) dead-time polarity effect reverses the power-vs-phase slope when the rail bridge loses ZVS. A standard single-phase-shift (SPS) PI loop will oscillate or reverse power here.
* *Omitted blocking cap & blind CT:* The BOM's `Series film capacitor` is not in `dab.cir.tmpl`; adding it alters the impedance and resonant behavior. Meanwhile, the 1:100 current transformer blocks DC, so it cannot detect transformer DC bias / saturation if the blocking cap shorts or is omitted.
* *Stiff rail assumption:* Modelling `Vrail` as a fixed DC source hides the **18–22 Vpp 100 Hz ripple** that modulates DAB phase/current at 100 Hz and propagates 100 Hz current ripple directly into the LFP battery.
* *Solar defeats battery-following rail:* During daytime solar production (when `V_mp` is 400–450 V), the "highest of the three wins" rule pins the rail high anyway, negating the claimed battery-following efficiency benefit during solar charging.

* **Suggested fix:** Re-simulate using real vendor SPICE MOSFET models (or realistic nonlinear $C_{oss}$), real capacitor ESRs, the actual series DC-blocking capacitor, and a 12 kW 100 Hz pulsating load on `4,480 µF`. Implement Extended/Dual Phase Shift (EPS/DPS) modulation for light-load ZVS and monotonic control, and add peak/valley current-mode or flux-balance control.
* **Confidence:** high.

16. **Cell terminal torque risks shearing welded M6 studs, and NTC placement masks cold-charging hazards**
* **Severity:** major
* **Where:** Section 1 ("Cell terminals"), Section 2 (`TH1`–`TH3`), Section 4 (`Flange nut`, `Contact paste, thread-lock`, `Temperature sensor`).
* **What is wrong and why:**
* *Stud shear risk:* The EVE LF280K datasheet specifies **6–8 N·m** (with **8 N·m** as the maximum anti-torsion limit for M6 studs). Setting assembly torque right at 8 N·m while using **liquid thread-locker** (which lubricates threads and increases bolt tension by 20–40% at a given wrench torque) and **serrated flange nuts** (which gall soft aluminum/tin-plated copper) risks snapping off welded studs—and thread-locker wicking onto the 64 mm² contact collar creates high-resistance hotspots at 167 A.
* *Blind low-temperature charge protection:* Placing only 3 NTCs "pressed against the bars" underneath a board dissipating 6.66 W of balancing heat will read artificially warm while an outer cell body is below 0 °C. Charging EVE LF280K cells below 0 °C causes rapid lithium plating and internal short circuits.

* **Suggested fix:** Torque dry (no thread-locker) to **6 N·m** using non-serrated flange nuts or Belleville/Nord-Lock washers (verifying thread engagement on delivered cells—1.5 mm spare thread is tight), and never put thread-locker near the current-carrying collar. Bond at least 4–6 NTCs directly to the aluminum cell cans (electrically insulated with Kapton/thermal pads) away from balancing heat, and enforce hard 0 °C charge cutoff in `BQ76952` OTP.
* **Confidence:** high (EVE LF280K torque limit checked against datasheet specs; exact weld limit still requires supplier confirmation per cell batch).

17. **Missing mandatory grid-code, off-grid, and IEC 62619 safety subsystems**
* **Severity:** major
* **Where:** Section 1, Section 4 (entire BOM).
* **What is wrong and why:** The design omits multiple certification-blocking items:
* *No off-grid N-PE bonding relay:* Required to reference Output Neutral to Earth in islanded mode so household RCDs trip on ground faults (and must open when on-grid).
* *No anti-islanding or DC-injection protection:* Grid-connected inverters must pass IEC 62116 / VDE-AR-N 4105 / G99 anti-islanding and keep DC current injected into the grid below 0.5% rated / 20 mA (a standard 100 A Hall sensor has offset drift far larger than 20 mA).
* *No secondary battery protector or thermal runaway containment:* IEC 62619 requires single-fault tolerance against overcharge (independent second-level IC/fuse if `U1` fails) and single-cell thermal runaway propagation testing—which open threaded-rod frames with clear polycarbonate covers and no inter-cell mica/ceramic barriers or fire-rated metal enclosure will fail.
* *No PV DC isolator switch* (mandatory for installation/service safety at 500 V DC) and *unverified DC breaking capacity (AIC)* on the 200 A fuse / 250 A breaker against the ~11.7 kA prospective short-circuit current.

* **Suggested fix:** Add a dedicated N-PE bonding relay, a fluxgate/high-precision DC-injection measurement loop, a secondary overvoltage protector IC (e.g., BQ7718/S-8205 class) wired into the safety loop or chemical fuse, a UL 94 V-0 / metal battery enclosure with inter-cell thermal barriers, a 500 V DC PV isolator switch, and verify ≥ 15–20 kA DC AIC ratings on the main fuse and breaker.
* **Confidence:** high.

18. **BOM cost ($983) is unrealistic by roughly $400–$700+ and omits mandatory parts**
* **Severity:** major
* **Where:** Section 4 (Parts list).
* **What is wrong and why:** Even at medium-high volume, several custom/safety-certified items are underpriced by 2×–5×, and critical parts are missing:
* *Underpriced lines:* `4 kW PQ65 transformer` with reinforced isolation & 60 A litz primary at `$9.00` (realistic: `$25–$45` each); `Series inductor` at `$1.50` (`$6–$12`); `Series film capacitor` for 61 A / 15 A @ 50 kHz at `$1.50` (`$6–$15`); `Solar boost inductor (0.8 mH 20 A sendust)` at `$5.50` (`$15–$25`); `6 kW output inductor` at `$9.00` (`$18–$30`); `IEC 62109-2 DC-sensitive RCMU` at `$6.00` (`$18–$35`); `Heatsink + 2 fans` at `$25` (`$60–$100`); `250 A 150 V DC MCCB` with ≥ 15 kA AIC at `$45` (`$80–$150`); `576 × 158 mm` 2-layer module PCB at `$9.00` (oversize panel surcharge).
* *Omitted mandatory hardware:* DC battery contactor + pre-charge (`$45–$80`), 2 extra grid neutral relays + N-PE relay + 3 output load-shedding relays (`$35–$60`), PV DC isolator (`$15–$25`), 4× HSE crystals + reinforced display CAN isolator (`$8–$12`), battery-side film caps (`$30–$50`), fire-rated battery enclosure & thermal barriers (`$80–$150`), plus SMT/THT assembly, conformal coating, and certification costs.

* **Suggested fix:** Re-baseline the BOM with distributor/vendor quotes for safety-certified components and add the missing disconnect, relay, thermal, and enclosure line items before making architecture trade-offs based on cost.
* **Confidence:** high.

19. **`U1.46 (CP1)` shorted to `BAT` wastes quiescent current, and `REG1`/`R3`/`Q1` run hot near current limit**
* **Severity:** minor
* **Where:** Section 2 (`U1.35 (REG1)`, `U1.46 (CP1)`, `U1.47 (BAT)`, `R3 = 220 Ω 0.5 W`, `Q1 = BCP56`, `R9 = 330 Ω`; nets `BAT`, `+3V3`, `REG_C`, `REGIN`).
* **What is wrong and why:**
* Tying `CP1` directly to `BAT` is permitted by BQ76952 Table 16-3 when FET drivers are unused, **but** consumes an extra ~200 µA if the charge pump is left enabled in registers/OTP.
* `+3V3` (`REG1`, max **45 mA** per datasheet) powers `U2` (~10 mA) + `U4` VCC1 (~5 mA) + `U3` LED (`6.4 mA`) + status/gauge LEDs (`up to 6.5 mA`) ≈ **28–32 mA** peak. At `VTOP = 29.2 V` and 32 mA, `R3` dissipates `0.23 W` (0.45 W at 45 mA limit) and `Q1` (`BCP56`) dissipates `(29.2 - 0.7 - 7.0 - 5.5) × 0.032 = 0.51 W` (0.60 W at 45 mA) on a board already heated by 6.66 W of balancing resistors.

* **Suggested fix:** Ensure charge pump is disabled in OTP, lower `U3` LED drive current by moving to a high-CTR/photo-MOSFET isolator (1–2 mA instead of 6.4 mA), increase `Q1` copper pour area, and verify `R3`/`Q1` junction temperatures at 55 °C ambient + active balancing.
* **Confidence:** high.

20. **Unspecified black-start / dead-battery recovery path and PV bypass-diode rail energization**
* **Severity:** question
* **Where:** Section 1 ("Power stages"), Section 4 (`Start-up supply from the rail`: "Optional"; `Bypass diode`: 600 V 30 A).
* **What is wrong and why:** If the battery BMS trips on undervoltage and opens the battery disconnect (once added), the `Main supply, battery-fed` has zero input power. Marking `Start-up supply from the rail` as "Optional" leaves no mechanism to start from solar or grid to recover a discharged battery. Conversely, with the `Bypass diode` connected directly from the PV input to the rail, daylight passively energizes the 400–500 V DC rail even when the inverter is commanded off, interfering with pre-start `R_iso` insulation checks and creating a service hazard.
* **Suggested fix:** Make the rail/grid start-up auxiliary supply mandatory, document the full black-start state machine (including how the BMS contactor closes to accept a recovery charge from solar/grid), and confirm whether the PV bypass diode is actually needed (removing it or placing the `R_iso` test and PV disconnect upstream of it).
* **Confidence:** high.

### Mandatory pre-connection test plan

Before connecting this hardware to a live 32S LFP battery, a solar string, or the AC grid, insist on completing these bench tests with current-limited lab supplies:

1. **Module board standalone & fault-injection bench test:** Power one board from a current-limited 20–30 V lab supply + resistor ladder simulating 8 cells. Verify custom OTP persistence across full power cycles, confirm `BQ76952` `DCHG`/`DDSG` trip on simulated OV (`3.65 V`), UV (`2.50 V`), OT (`55 °C`), and cold charge (`0 °C`) with `U2` held in reset, test SHUTDOWN entry and hardware wake-up, and inject a single reversed cell (via current-limited supply) while probing `VC(n)-VC(n-1)` and balancing-path current.
2. **Module thermal & CAN stress test:** Run 4 simultaneous balancing channels at 3.65 V/cell inside an environmental chamber at 55 °C under the polycarbonate cover; measure `Q110`–`Q180`, `R112`–`R183`, `Q1`, `R3`, and NTC offset drift, while running continuous CAN bus traffic across all 4 modules to verify zero error frames.
3. **Isolation & Hi-Pot verification:** Perform dielectric withstand (Hi-Pot) and creepage/clearance audits across all reinforced boundaries (DAB transformers, auxiliary flyback, display CAN isolator, safety loop optocouplers) before applying greater than 60 V DC.
4. **Pre-charge, contactor & short-circuit coordination test:** Verify contactor pre-charge waveform (inrush less than 5 A), hardware safety-loop trip latency (contactor drop-out under 20 ms with both MCUs halted), and reverse-polarity lockout on a current-limited 117 V supply.
5. **DAB & inverter double-pulse and light-load stability tests:** Run double-pulse tests on battery-side (200/250 V) and rail-side (650 V) bridges at full peak current to measure actual $V_{DS}$/$V_{CE}$ overshoot and snubber performance. Test single-stage DAB at 0–4 kW across 80–117 V to verify monotonic light-load control, real capacitor case temperatures, and ZVS boundaries.
6. **Common-mode leakage, RCMU & single-fault output tests:** Connect an artificial PV-to-Earth capacitor (`1 µF` + `10 Ω`) while running the revised output/neutral topology into a dummy load and grid simulator; verify common-mode leakage stays well below IEC 62109-2 limits, test RCMU trip thresholds (30/60/150/300 mA AC and DC), verify relay weld-detection, and inject a simulated shorted output IGBT to confirm safe load disconnection.
7. **Full-load thermal soak & load-dump test:** Run at 12 kVA (PF 0.8) from 80 V to 117 V in a 40 °C chamber until thermal equilibrium (checking heatsink, magnetics, and DC-link capacitor core temps), then perform a 12 kW-to-0 W step load dump at 117 V battery to confirm rail peak stays safely below capacitor ratings.

			***Turn this review into a lowest-cost redesign that closes the critical findings. Show the revised power one-line and specify the battery-monitor changes by part and net.***

### 1. Architecture Summary (Critical Findings #1–#10 Closed)

To fix all ten critical findings at minimum BOM cost, the redesign keeps the 3-stage DAB and 650 V semiconductor ecosystem but eliminates the redundant 3-leg + 50 Hz neutral inverter stage in favor of **one 12 kVA bidirectional HERIC inverter/charger** feeding a **common 63 A AC bus** with downstream load-shedding relays. Re-rate the unit explicitly to **12 kVA / 10 kW at PF 0.83** (12 kW at PF 1.0 when cool; battery current capped at 140 A continuous to respect the EVE LF280K 0.5C rating).

| Critical Finding Closed | Lowest-Cost Fix |
| --- | --- |
| **#1** No battery disconnect / pre-charge | Add 200 A DC contactor `K_BAT` on `BAT+` (hard-wired to safety loop), `K_PRE` + `33 Ω / 50 W` pre-charge, hardware reverse-polarity lockout (`V_bat < 50 V`), move 40 W battery flyback downstream of `K_BAT`, and make the rail/grid start-up supply mandatory.
| **#2** 50 Hz neutral leg CM leakage | Replace the 3 PWM legs + 50 Hz neutral leg with **one 12 kVA bidirectional HERIC bridge** (same 10 × 650 V 75 A IGBTs total) + symmetric split inductors (`L_L`, `L_N`) + interlocked off-grid `K_NPE` relay. HF common-mode stays fixed at `V_dc/2`; 50 Hz PV-to-Earth swing becomes a smooth 115 V RMS sine (~18–36 mA into 0.5–1 µF, zero switching spikes, below IEC 62109-2's 300 mA continuous limit).
| **#3** Software load shedding without relays | Place 3 electromechanical load-shedding relays (`K_L1` 20 A, `K_L2` 30 A, `K_L3` 40 A) downstream of the common AC bus so shed loads are physically disconnected and protected from shorted IGBTs.
| **#4** Single-pole grid relay / impossible 63 A / coil burnout | Connect **4 × 80 A relays** (2 series L + 2 series N, Hongfa `HF167F` with PWM coil economizer and pre-close weld sense) directly to the 63 A common AC bus upstream of `K_L1–K_L3`, allowing full 63 A grid pass-through with parallel HERIC charging.
| **#5** Open/inverted/software-dependent safety loop | Program custom `BQ7695202` production OTP (LFP limits, active-HIGH push-pull 3.3 V `DCHG`/`DDSG`), replace stacked `Q2–Q4` + `LTV-817S` with 3-input AND gate `U5` (`SN74LVC1G11`) + 5 kVrms PhotoMOS `U3` (`TLP241AF`), add Module 4 loopback `JP4` + `R14 (1 kΩ)` EOL resistor, and window-monitor loop current on the main board.
| **#6** Balancing P-FET fails to turn on / overheats | Drop-in replace `Q110–Q180` (`AO3401A`) with SOT-23 low-$V_{CE(sat)}$ PNP BJTs `PBSS5240T` (`1=B, 2=E, 3=C`; hard saturation at `V_EB ≈ 0.7 V`), vent cover, and bond `TH1–TH3` directly to insulated cell cans.
| **#7** Reversed-cell Schottky clamp & body-diode drain | Remove `D112–D182`, `D111–D181`, `R111–R181`, and `F191`/`D190`. Replace soldered sense pads with keyed pluggable 10-pin header `J10`; verify pin-to-pin polarity with a multimeter or passive 8-LED test plug before mating.
| **#8** Permanently bricked in `BQ76952` SHUTDOWN | Wire `U1.22 (TS2)` through `R15 (10 kΩ)` to `SW1` via dual diode `D3` (`BAT54C`) for local wake, and to optocoupler `U6` (`LTV-817S`) powered by `+5V_BUS` for automatic remote wake over the existing 6-wire cable.
| **#9** Battery-side bulk caps 3× ripple overload | Interleave the 3 DAB stages by 120° and add `2 × 40 µF 250 V` polypropylene DC-link film caps (`80 µF/stage`, ≥25 A RMS @ 100 kHz) directly across each battery bridge to shunt ~75% of HF ripple off the 12 electrolytics.
| **#10** 500 V rail cap overvoltage / 380 V clipping | Change rail electrolytics to **`16 × 1,200 µF 315 V` in `2S8P` (`4,800 µF / 630 V`)** + `6 × 10 µF 630 V` film caps, clamp rail to **`400–445 V`** (`n = 4.1`, OVP trip 480 V), delete PV `Bypass diodes`, and add a 500 V DC PV isolator.


---

### 2. Revised Power One-Line Diagram

```text
====================================================================================================
BATTERY DOMAIN (80–117 V DC)                  |  HV DC RAIL (400–445 V nom, 630 V rated)
==============================================|=====================================================
[32S LFP Pack: 4x 8S Modules]                 |  PV1 (≤500Voc,18A) -> [500V DC Isolator] -> [SPD/R_iso]
  |  (300A Shunt on BAT-)                     |    -> [L_pv1 0.8mH] -> [Q_pv1 650V] + [D_sic1 650V] --+
  +-> [200A Fuse ≥15kA] -> [250A 2P DC MCCB]  |       (Bypass diode REMOVED)                          |
  |                                           |  PV2 (≤500Voc,18A) -> [500V DC Isolator] -> [SPD/R_iso]
  +---> [K_BAT: 200A ≥150VDC Contactor] --+   |    -> [L_pv2 0.8mH] -> [Q_pv2 650V] + [D_sic2 650V] --+
  |       ^ (HW Safety Loop + Rev-Pol     |   |                                                       |
  |       |  Lockout <+50V, MCU-indep.)   |   |  +--------------------[ DC+ RAIL ]--------------------+
  +---> [K_PRE 30A]--[R_PRE 33Ω 50W]------+   |  |                                                    |
                                          |   |  |  [Rail Bank: 16x 1200uF 315V (2S8P = 4800uF/630V)] |
  +---[Main 40W Aux Flyback] (downstream!)<---+  |  [Balance/Bleed: 4x 47kΩ 1W]                       |
  |                                       |   |  |  [HF Film: 6x 10uF 630V distributed at bridges]    |
  |   +---[DAB 1 (4kW, 0°)]---+           |   |  |  [OVP Clamp / Dump: 510V]                          |
  |   | 80uF Film + 4x470uF   |===[XFMR1]=|===+==|  [Mandatory Rail/Grid Start-up Aux Supply]         |
  +---+---[DAB 2 (4kW, 120°)]-+===[XFMR2]=|===+==|                                                    |
  |   | 80uF Film + 4x470uF   |   n=4.1   |   |  +--------------------[ DC- RAIL ]--------------------+
  |   +---[DAB 3 (4kW, 240°)]-+===[XFMR3]=|===+                           |
  |     (250V MOSFETs, EPS    | (Reinf.   |                               v
  |      light-load control)  |  Isol.)   |   ======================================================
                                          |   SINGLE 12 kVA BIDIRECTIONAL HERIC INVERTER / CHARGER
                                          |   ======================================================
                                          |     H4 Bridge (S1–S4): 8x 650V 75A IGBT (2// per pos)
                                          |     AC Freewheel (S5,S6): 2x 650V 75A fast IGBT (anti-series)
                                          |        |                                   |
                                          |    [L_L 0.35mH 55A/90Asat]            [L_N 0.35mH 55A/90Asat]
                                          |        |------------[10uF X2]--------------|
                                          |        |        [63A AC EMI Filter]        |
                                          |        |       [DC-Sens. RCMU 30/300mA]    |
                                          |        v                                   v
                                          |   ====[ COMMON 63 A AC BUS (AC_L / AC_N) ]==============
                                          |        |        |         |         |         |
                                          |        |        |         |         |    [K_NPE 30A]
                                          |        |        |         |         |    (Closed ONLY
                                          |        |        |         |         |     off-grid -> PE)
                                          |        |        |         |         |
                                          |   +----+----+   |         |         |
                                          |   | 4x 80A  |   |         |         |
                                          |   | HF167F  |   |         |         |
                                          |   | (2xL +  |   |         |         |
                                          |   |  2xN,   | [K_L1 20A][K_L2 30A][K_L3 40A]
                                          |   | PWM hold| [16A Fuse][20A Fuse][32A Fuse]
                                          |   | + weld  |   |         |         |
                                          |   |  sense) |   v         v         v
                                          |   +----+----+  OUT 1     OUT 2     OUT 3
                                          |        |       2.5 kW    3.5 kW    6.0 kW
                                          |   [SPD/Inrush] (Crit.)  (Med.)    (Shed/AC)
                                          |        |
                                          |        v
                                          |   GRID (230 V 63 A)

```

---

### 3. Power-Stage Sizing Verification

* **Contactor & Pre-charge:** Total battery-side bus capacitance is `12 × 470 µF + 6 × 40 µF = 5,880 µF`. With `R_PRE = 33 Ω (50 W pulse wirewound)`, peak inrush at 117 V is `3.55 A`, 95% charge time is `3τ = 0.58 s`, and single-pulse energy is `0.5 × 5.88 mF × 117² = 40.2 J`. Moving the 40 W battery flyback downstream of `K_BAT` drops open-contactor standby drain to `< 100 µA`.

* **DAB Battery Stage:** Interleaving 3 stages at `0°/120°/240°` plus `2 × 40 µF 250 V` polypropylene film per stage (`|Z| ≈ 20 mΩ` at 100 kHz vs `~60 mΩ` for four `470 µF 160 V` electrolytics) diverts ~75% of the 23.8 A RMS ripple into the film caps, keeping each electrolytic near `~1.5 A RMS`. Adjust turns ratio `n` from `4.2` to **`4.1`** (`4.1 × 102.4 V = 420 V`, centered in `400–445 V`), upgrade battery MOSFETs to **250 V** (or clamp `< 160 V` via laminated bus + RC snubber), and use Extended Phase Shift (EPS) below 1.2 kW/stage to eliminate the negative-phase light-load reversal.

* **DC Rail (`400–445 V` operating, `630 V` rated):** `16 × 1,200 µF 315 V` in `2S8P` yields `4,800 µF / 630 V` (`26%` margin even at 500 V cold-morning PV $V_{OC}$). At 12 kW / 400 V, 100 Hz ripple is `19.9 Vpp` (trough `390 V` > `358 V` peak at 253 V grid + drops) and 100 Hz ripple current is `21.2 A RMS` (`2.65 A/string`, within typical `3.2 A` snap-in rating). Six `10 µF 630 V` film caps absorb HF switching ripple.
* **HERIC Inverter & Grid Interface:** Uses **10 × 650 V 75 A IGBTs** (same total count as the original 3-leg + neutral design) and **3 gate drivers** (down from 5). `S5` and `S6` are switched synchronously during the zero vector for 4-quadrant PF 0.8 and bidirectional grid charging. `L_L = L_N = 0.35 mH` (`55 A RMS / ≥ 90 A` saturation) decouples HF common-mode transients from Grid/Earth. Upstream grid RCD must be 100 mA or 300 mA Type A/B (standard for transformerless HERIC inverters).

---

### 4. Battery-Monitor Board Redesign (By Part and Net)

All reference designators and pin names correspond directly to Section 2 of the review pack. This closes Critical Findings #5, #6, #7, #8 and the co-located PCB defects (#11 HSE CAN clock, #12 SWD back-powering, #13 fused `GND` return).

#### A. Parts to Remove

* `D111, D121, D131, D141, D151, D161, D171, D181` (8× red LEDs) and `R111, R121, R131, R141, R151, R161, R171, R181` (8× `150 Ω`): replaced by pre-mate commissioning polarity check on pluggable harness `J10`.
* `D112, D122, D132, D142, D152, D162, D172, D182` (8× `BAT54WS`): failed BQ76952's `-0.3 V` abs max and injected 10–40 mV hot reverse-leakage error into LFP sense nodes.
* `F100` (`1 A`), `F191` (`1 A`), `D190` (`BAT54WS`): eliminates the single-fault `GND`-float destruction path (`U1.17 VSS` now ties solidly to Cell 1 negative `S0`).
* `J100–J180`, `J190`, `J191` (11× soldered test-point pads): consolidated into keyed pluggable connector `J10`.
* `Q2, Q3, Q4` (3× `BSS138`): replaced by 3-input CMOS AND gate `U5`.

#### B. Parts to Replace / Modify

| RefDes | Original | Replacement | Reason / Pinout Check |
| --- | --- | --- | --- |
| `Q110–Q180` | `AO3401A` (`SSM3J328R` in BOM), SOT-23 | **`PBSS5240T`** (40 V, 2 A low-$V_{CE(sat)}$ PNP BJT, SOT-23) | Direct footprint & pinout drop-in (`1=B, 2=E, 3=C` matches `1=G, 2=S, 3=D`). Turns on hard at `V_EB ≈ 0.7 V` with ~13.8 mA base drive (`< 55 mW` loss).
| `U3` | `LTV-817S`, SMDIP-4 | **`TLP241AF(D4,LF1)`** (40 V / 2 A PhotoMOS SSR, 5000 Vrms, 8 mm creepage, VDE EN 60747-5-5) | Non-polarized, `R_on ≤ 0.15 Ω` (4 in series = `0.6 Ω`), no CTR cliff, reinforced insulation.
| `R9` | `330 Ω` (`0603`) | **`390 Ω`** (`0603`) | Sets `U3` LED current to `(3.3 - 1.2) / 390 = 5.4 mA` (within Toshiba's 5–7.5 mA recommended band; max trigger `I_FT = 3 mA`).
| `TH1–TH3` | 10 kΩ NTC pressed to busbars | **10 kΩ NTC on flying leads** bonded to cell aluminum cans (Kapton-insulated) | Prevents 6.66 W balancing resistor heat from masking sub-0 °C cell temperatures during charging.


#### C. Parts to Add

| RefDes | Part / Value | Package | Function |
| --- | --- | --- | --- |
| `J10` | Keyed 10-pin sense/power header (Molex Micro-Fit 3.0 `43045-1012` or JST-XH 10-pin) | THT/SMD | Pluggable cell harness; allows pre-mate polarity check with multimeter or passive 8-LED test plug. |
| `U5` | `SN74LVC1G11DBVR` (3-input positive-AND gate, ±24 mA @ 3.3 V) | SOT-23-6 | Combines `DDSG`, `DCHG`, and `MCU_OK`; directly drives `U3` LED without stacked `V_GS` loss. |
| `C10` | `100 nF 16 V` | `0603` | Local decoupling for `U5`. |
| `JP4` | `SolderJumper_2_Open` | SMD | End-of-line safety-loop closure (bridge on Module 4 only). |
| `R14` | `1.0 kΩ 1% 0.25 W` | `0805` | End-of-line loop resistor; enables main-board window comparator to detect both open loop AND shorted loop/SSR. |
| `D3` | `BAT54C` (dual common-cathode Schottky) | SOT-23 | Isolates `U1.22 (TS2)` wake from `U2.18 (PA8)` gauge button on `SW1`. |
| `R15` | `10 kΩ` | `0603` | Current-limiting wake resistor into `U1.22 (TS2)`. |
| `U6` | `LTV-817S` (5000 Vrms optocoupler) | SMDIP-4 | Remote wake-from-SHUTDOWN triggered whenever inverter energizes `+5V_BUS`. |
| `R16` | `1.0 kΩ` | `0603` | Sets `U6` LED current (`~3.8 mA` from `+5V_BUS`; 15 mA total across 4 modules). |
| `Y1` | `8.000 MHz` 3.3 V CMOS oscillator (±50 ppm) | `2016/2520` | Feeds `U2.2 (PC14 / OSC_IN)` in `HSEBYP` mode for ISO 11898 CAN clock accuracy (LQFP-32 has no `PF0`/`PF1` crystal pins). |
| `C11` | `100 nF 16 V` | `0603` | Local decoupling for `Y1`. |
| `R17` | `1.0 kΩ` | `0603` | Series sense resistor on `J3.4` so an SWD probe can sense 3.3 V without back-powering `U1.35 (REG1)`.


#### D. Exact Netlist Delta (Modified / Added / Deleted Nets)

```text
--- DELETED NETS ---
B0, LEDK1..LEDK8, LOOP_K1, LOOP_K2, LOOP_K3, PWR_N, SENSE0

--- MODIFIED NETS ---
+3V3:      C4.1  C5.1  C6.1  C8.1  C10.1  C11.1  R5.1  R6.1  R17.1  U1.35(REG1)  U2.4(VDD)  U4.1(VCC1)  U5(VCC)  Y1(VDD)
           (Removed J3.4 direct tie and R9.1; added U5, Y1, R17, C10, C11)
+5V_BUS:   C9.1  J1.1  J2.1  R16.1  U4.8(VCC2)
GND:       C1.2..C8.2  C10.2  C11.2  D20.1..D25.1  J3.1  J10.1(S0)  JP2.2  JP3.2  R2.2  R8.2  R10.2  R11.2  R12.2  R100.1  R112.2  R113.2  SW1.2  TH1.2..TH3.2  U1.17(VSS)  U1.18(SRP)  U1.20(SRN)  U1.41(LD)  U2.5(VSS)  U3.2(K)  U4.4(GND1)  U5(GND)  U6.3(E)  Y1(GND)
           (Removed F191.2, D190.2, Q4.2; added direct unfused J10.1(S0), R100.1, R112.2, R113.2, U3.2, U5, U6.3, Y1)
GND_BUS:   C9.2  J1.2  J2.2  U4.5(GND2)  U6.2(K)
B1..B7:    F1n0.2  Q1n0.2(E)  R1n0.1  R1(n+1)2.2  R1(n+1)3.2   (Removed D1(n+1)1.2 and R1n1.1; Q1n0 is PBSS5240T)
B8:        F180.2  Q180.2(E)  R180.1                           (Removed R181.1)
BAL1..BAL8: Q1n0.3(C)  R1n2.1  R1n3.1                          (Q1n0 pin 3 is Collector)
VC0:       C110.2  R100.2  U1.16(VC0)                          (Removed D112.2)
VC1..VC6:  C1n0.1  C1(n+1)0.2  Q1n0.1(B)  R1n0.2  U1.(16-n)    (Removed D1n2.1, D1(n+1)2.2; Q1n0 pin 1 is Base)
VC7:       C170.1  C180.2  Q170.1(B)  R170.2  U1.1(VC15)..U1.9(VC7)  (Removed D172.1, D182.2)
VC16:      C180.1  Q180.1(B)  R180.2  U1.48(VC16)              (Removed D182.1)
SENSE1..8: F1n0.1  J10.(n+1)                                   (Moved from J110..J180 to J10.2..J10.9)
PWR_P:     F190.1  J10.10                                      (Moved from J190 to J10.10)
DCHG:      R11.1  U1.31(DCHG)  U5(B)                           (Moved from Q3.1 to U5 input B)
DDSG:      R10.1  U1.32(DDSG)  U5(A)                           (Moved from Q2.1 to U5 input A)
MCU_OK:    R12.1  U2.9(PA2)  U5(C)                             (Moved from Q4.1 to U5 input C)
OPTO_A:    R9.2  U3.1(A)                                       (R9.1 now driven by U5(Y), not +3V3)
LOOP_B:    J2.5  JP4.1(A)  U3.3(D)                             (Added EOL loopback jumper JP4)
LOOP_RTN:  J1.6  J2.6  R14.2                                   (Added EOL resistor R14)
BUTTON:    D3.1(A1)  U2.18(PA8)                                (Isolated from SW1.1 via D3A; enable internal pull-up)

--- ADDED NETS ---
LOOP_DRV:  R9.1  U5(Y)
LOOP_EOL:  JP4.2(B)  R14.1
SW1_COM:   D3.3(K)  SW1.1
TS2_WAKE:  D3.2(A2)  R15.1  U6.4(C)
TS2_PIN:   R15.2  U1.22(TS2)
WAKE_A:    R16.2  U6.1(A)
HSE_CLK:   U2.2(PC14)  Y1(OUT)
SWD_VREF:  J3.4  R17.2

```

#### E. Mandatory `U1` (`BQ7695202`) Production OTP Configuration

Program OTP before board shipment so `U1` operates autonomously with `U2` absent or crashed:

* **LFP Protections:** `COV = 3.65 V`, `CUV = 2.50 V`, `OTC = 55 °C`, `UTC = 0 °C` (hard cold-charge block), `OTD = 60 °C`, `OTINT = 85 °C`.
* **Fault Output Pins (`DCHG Config` & `DDSG Config`):** Enable `DCHG`/`DDSG` pin functions, set **`OPT5 = 1`** (active-HIGH = healthy, active-LOW = fault), **`OPT1 = 1`** (push-pull active drive), **`OPT3 = 1`** (3.3 V `REG1` drive level).
* **Power & Clocks:** Disable FET charge pump (`CP1` tied to `BAT`), configure `TS2 Config = 0x00` (SHUTDOWN wake-only), set `Cell Balancing Max Cells = 3` (limits peak balancing heat to `5.0 W` at 3.65 V) with balancing thermal cutoff at `65 °C`, and keep `REG1 = 3.3 V` enabled at boot.

* **Firmware Note:** `BQ7695202` defaults to **I2C with CRC**; `U2` firmware must compute 8-bit CRC on all I2C frames and enable `HSEBYP` on `PC14` for `FDCAN`.

---

### 5. Net BOM Cost Delta (Incremental Over Original Estimates)

Using realistic volume pricing deltas (not the original underpriced estimates for magnetics/enclosure):

| Change | Net Qty Delta | Incremental Cost (USD) |
| --- | --- | --- |
| Battery contactor `K_BAT` (200 A) + pre-charge (`K_PRE`, `R_PRE`, lockout) | +1 set | +$42.00 |
| Battery-side DC-link film caps (`6 × 40 µF 250 V`) | +6 | +$24.00 |
| Rail caps: `8 × 560 µF 500 V` → `16 × 1,200 µF 315 V` + `2 × 10 µF 630 V` extra film | +8 elec, +2 film | +$10.00 |
| PV: remove 2× bypass diodes; add 500 V DC 2P isolator | -2 diode, +1 isol | +$14.00 |
| Inverter: 3-leg+neutral → single HERIC (same 10 IGBTs, -2 drivers, -1 inductor, -2 EMI filters) | Net savings | -$22.00 |
| Grid & load relays: +2× `HF167F` (N), +1× `K_NPE`, +3× load relays (`K_L1–K_L3`), +coil PWM | +6 relays | +$26.00 |
| Module boards (×4): `-24× LED/R/BAT54`, `-2× fuse`, `-3× BSS138`, `+J10`, `+PBSS5240T`, `+TLP241AF`, `+U5/U6/D3/Y1` | 4 boards | +$9.20 (`+$2.30/bd`) |
| **Total net incremental delta to close all 10 critical findings** |  | **≈ +$103.20** |

*(Note: this `$103` delta covers only the critical-finding hardware changes; realistic pricing for the custom magnetics, heatsink, MCCB, and IEC 62619 battery enclosure from Finding #18 still applies separately.)*

		***Turn the redesign into a revised BOM. Give candidate part numbers, quantities and realistic volume prices, show what was added or removed, and calculate the cost delta from the 			original $983.03. but before we do, The attached file lists what two earlier reviews found (S1 to S24, B1 to B29) and the fix proposed for each. check that these has been addressed***

## 1. Audit of Earlier Review Findings (`S1–S24`, `B1–B29`)

Checking all 53 findings from `findings.md` against the previous redesign reveals **19 gaps** that were either missed or only partially covered—most critically **B2** (dual charge/discharge safety loops), **B1/B12** (inline 125 V DC fuses at the stud lug), **B16** (8 mm reinforced CAN isolator on all 4 module boards), **B28** (base-emitter transient clamps on the balancing transistors), **S3** (per-stage battery fuses), **S12** (toggling alive-signal relay/gate-power interlock), **S13** (precision AC DC-injection shunt), and **S20** (single MCU timing both DAB bridges). Every hardware gap below has been folded into the revised BOM in Section 2.

### System Findings (`S1–S24`)

| ID | Status vs. Previous Redesign | Notes & Changes Folded Into Revised BOM |
| --- | --- | --- |
| **S1** | **Closed (stronger fix)** | Single 12 kVA bidirectional HERIC + symmetric `L_L`/`L_N` inductors achieves lower HF leakage and fewer inductors/IGBTs than keeping 3 separate PWM legs + a fast-switched 52 A neutral leg. |
| **S2** | **Partial → Closed** | Keeping 3 physical load-shedding relays (`K_L1–K_L3`) is strictly safer than software-only shedding (eliminates floating/live "shed" circuits). Added 500 V AC/DC-rated output fuses (`16/20/32 A`) and a hardware AC DC-offset/OV trip to the BOM. |
| **S3** | **Partial → Closed** | Contactor `K_BAT` is superior to a one-shot shunt-trip MCCB (resettable, zero standby drain). Added **3× 80 A 150 V DC per-stage fast fuses**, a **2 A 150 V DC aux-supply fuse**, and upgraded the main fuse to ≥20 kA DC AIC. |
| **S4** | **Partial → Closed** | 4× `HF167F` grid relays + weld-sense + `K_NPE` already included; added **63 A gG grid-side fuse** and `K_NPE` auxiliary status monitoring. |
| **S5** | **Partial → Closed** | Pre-charge (`K_PRE` + `33 Ω 50 W`) already included; added **hardware 125 V battery-bus OV trip/clamp** and upgraded the 200 A ESS power connectors/cables to **HVIL pilot-pin** versions. |
| **S6** | **Closed** | `6× 40 µF 250 V` DC-link film caps + 120° 3-stage interleaving. |
| **S7** | **Gap → Closed** | Added **both primary and secondary** DC-blocking film cap sets, specified a small transformer core gap, and replaced the 1:100 CTs (which are blind to DC flux walk) with **DC-capable isolated Hall sensors**. |
| **S8** | **Partial → Closed** | Changed target series inductance to **`3.0 µH` battery-side (`~50 µH` rail-side)**, added per-stage current loop via Hall sensors, and raised rail floor to ≥420 V below 90 V battery. |
| **S9** | **Partial → Closed** | Raised grid-connected rail floor from 400 V to **415 V** (`415–445 V` on-grid, `400–445 V` off-grid). |
| **S10** | **Closed** | `16× 1,200 µF 315 V` (`2S8P = 4,800 µF / 630 V`) supports 500 V strings with 26% cap margin + **hardware 490 V OVP trip/dump**. |
| **S11** | **Closed** | `2S8P` (`4,800 µF / 630 V`) + `6× 10 µF 630 V` film exceeds 10× 500 V ripple capacity; slow voltage loop limits 100 Hz battery ripple. |
| **S12** | **Gap → Closed** | Added **toggling "alive" charge-pump watchdog** for relay/contactor enable, **hardware fault latch cutting gate-drive `VCC**`, and series gate/sense protection clamps. |
| **S13** | **Gap → Closed** | Added **1 mΩ low-TCR shunt + `AMC1301DWV` isolated amplifier** on the AC/grid leg for <20 mA DC-injection measurement. |
| **S14** | **Closed** | Moving the 40 W battery flyback downstream of `K_BAT` eliminates standby pack drain. |
| **S15** | **Closed** | HERIC inductors sized for `90 A` saturation (AC compressor startup); 0.4 s collapsed-output shutdown in firmware. |
| **S16** | **Firmware / Scope** | Country-specific grid-code protections (VDE-AR-N 4105 / G99 / IEEE 1547) remain firmware requirements. |
| **S17** | **Closed (stronger fix)** | Putting 4× 80 A grid relays on the 63 A common AC bus gives full 63 A pass-through to all 3 outputs while HERIC charges in parallel—eliminating the 6 kW bottleneck `findings.md` accepted. |
| **S18** | **Hardware Ready** | Standards-blocking hardware included (reinforced isolation, 4× grid relays, `K_NPE`, RCMU, PV isolator, metal pack enclosure); formal lab test scope depends on personal vs. commercial build. |
| **S19** | **Sim Task** | Re-run DAB SPICE with ±20% `L_s`, cable inductance, real cap ESR, saturable core, and 80 V battery / 450 V solar rail. |
| **S20** | **Gap → Closed** | Upgraded battery-side MCU to **`STM32G474CET6`** (HRTIM times all 6 DAB bridges directly); moved non-isolated bootstrap drivers (`6×`) to the battery side and **reinforced isolated dual drivers (`6× UCC21520DW`)** to the rail side. |
| **S21** | **Closed** | Full BOM re-priced at realistic 1k–5k volume quotes in Section 2. |
| **S22** | **Gap → Closed** | Upgraded solar boost diodes to **30 A 650 V SiC Schottky**, battery copper bars to **200 A**, and HERIC IGBTs to 75 A co-packed fast-diode parts. |
| **S23** | **Partial → Closed** | Upgraded fans to **3/4-wire tach** (`120 mm`), added **PV gPV fuses + reverse-polarity clamp**, hardware watchdogs, and cold-charge OTP inhibit; arc-fault detection (AFCI) remains optional/regional. |
| **S24** | **Gap → Closed** | Consolidated EMI filters onto the common 63 A AC bus and capped total AC-to-PE Y2 capacitance at **≤13.6 nF**.


### Battery Module Findings (`B1–B29`)

| ID | Status vs. Previous Redesign | Notes & Changes Folded Into Revised BOM |
| --- | --- | --- |
| **B1** | **Gap → Closed** | Moved all sense/supply fuses off the PCB to **inline fuses at the cell-stud ring lugs**; added **`1 kΩ` + `100 nF` + `BAT54S**` clamp on `TH1–TH3` flying leads. |
| **B2** | **Critical Gap → Closed** | Previous redesign merged `DCHG` and `DDSG` into one loop (blacking out the house on a full/cold battery). Split into **two independent loops (`CHG_LOOP`, `DSG_LOOP`)** on an **8-wire cable** using `SN74LVC2G08` + **2× `TLP241AF**`, driving a hardware directional comparator on the main board's 300 A shunt. |
| **B3** | **Gap → Closed** | Main board hardware cuts DAB charging if `CHG_LOOP` opens, cuts discharging if `DSG_LOOP` opens, and opens `K_BAT` immediately if **both** loops open or forbidden-direction current persists >50 ms. |
| **B4** | **Closed** | Keyed 10-pin pluggable connector `J10` acts as the arming plug; check pin-to-pin polarity with a multimeter or reusable passive test plug before mating (no permanent LEDs/Schottkys on sense nodes). |
| **B5** | **Closed** | Cut-to-length leads + `J10` arming check + 1 A 125 V inline fuse at lug + firmware plausibility check before balancing. |
| **B6** | **Closed** | Single negative lead (`S0`) tied directly to `U1.17 (VSS)` and `R100` (with a single 2 A 125 V inline fuse at the negative lug; no split `PWR_N`/`F191` float hazard). |
| **B7** | **Closed** | `D190` removed; supply leads cut to length and verified before mating `J10`. |
| **B8** | **Closed** | Custom OTP sets `DCHG`/`DDSG` active-HIGH healthy, push-pull 3.3 V; firmware verifies registers at boot. |
| **B9** | **Partial → Closed** | Added **AC-coupled retriggerable charge-pump watchdog** (`10 nF + BAT54S + 100 kΩ`) so `U2` must toggle `MCU_ALIVE` to keep either loop closed, plus **dual `1 kΩ` EOL resistors** (`R14A`, `R14B`) for main-board window sensing. |
| **B10** | **Closed** | Production OTP pre-programmed on fixture (`BQ7695202`); `C7` (`100 nF`) on `NRST` + `R8` (`100 kΩ`) on `RST_SHUT`. |
| **B11** | **Closed** | `U6` (`TLP385`/`LTV-817M` 8 mm) wakes `TS2` from `+5V_BUS`; `SW1` wakes locally via `BAT54C` + `10 kΩ`; storage mode in firmware. |
| **B12** | **Gap → Closed** | Replaced 32–63 V 1206 SMD fuses with **125 V DC, ≥300 A IR inline axial fuses** (`Littelfuse 0251` / `0452` class) at the ring lugs. |
| **B13** | **Firmware** | Fixed stud assignments + link-bar IR compensation using the main 300 A shunt (spare `VC8–VC15` inputs optional if busbar voltage monitoring is wanted later). |
| **B14** | **Firmware/OTP** | Enable BQ76952 open-wire pull-down checks in OTP/firmware. |
| **B15** | **Closed** | `2× TLP241AF` PhotoMOS (`R_on ≤ 0.15 Ω`, zero CTR degradation) allows 0.5–1 mA loop sense current with deterministic window thresholds. |
| **B16** | **Gap → Closed** | Upgraded all 4 module boards from `ISO1050DUB` (4 mm basic) to **`ISO1042BDWVR`** (SOIC-8 wide, **8.0 mm creepage**, 5 kVrms reinforced) + 8 mm `TLP241AF` / `LTV-817M`. |
| **B17** | **Closed (flag on `findings.md`)** | `findings.md` says "Add a crystal", which **cannot work** on LQFP-32 `STM32G0B1KBT6` (`OSC_OUT` is not bonded out). BOM uses an **active 8.000 MHz CMOS oscillator (`Y1`)** feeding `PC14 (OSC_IN)` in `HSEBYP` mode. |
| **B18, B29** | **Closed** | Replaced `AO3401A`/`SSM3J328R` with **`PBSS5240T` PNP BJTs** (SOT-23 drop-in, turns on cleanly at `V_EB ≈ 0.7 V` across 3.4–3.5 V LFP). |
| **B19** | **Closed** | OTP capped at 3 concurrent non-adjacent cells (`5.0 W` max at 3.65 V) + vented UL 94 V-0 polycarbonate cover. |
| **B20** | **Gap → Closed** | Upgraded `C110–C180` (`220 nF 50 V X7R`) to **soft-termination / flex-term MLCCs** (`Murata GCJ` / `TDK CGA`) to prevent flex cracking shorts. |
| **B21** | **Gap → Closed** | Upgraded `R3` to **`220 Ω 1 W` (2512)**, `C3`/`C4` to **`4.7 µF 16 V X7R 0805`** (meets ≥2.2 µF effective after DC bias), and disabled charge pump in OTP. |
| **B22** | **Gap → Closed** | Added **distinct keying** on 8-way `J1` (IN) vs. `J2` (OUT) plus **`PESD2CAN`**, **`SMBJ5.0A`**, and **`10 µF`** bulk cap on `+5V_BUS`. |
| **B23** | **Gap → Closed** | Moved `SW1` off `PA8` to **`PB5` (`WKUP6`)**, added **`10 kΩ` pull-down on `PA14-BOOT0**`, and expanded `J3` to **5-pin** (adding `NRST` + `1 kΩ` `R17` on `VREF`). |
| **B24** | **Closed** | Firmware updates over CAN bootloader; `J3` bench-only / DNP with isolated probe warning. |
| **B25** | **Gap → Closed** | Added `100 nF` filter caps + `1 kΩ` + `BAT54S` on all 3 cell-can NTC inputs (`TS1`, `TS3`, `HDQ`). |
| **B26** | **Closed** | Eliminated by removing permanent reversed-cell LEDs `D111–D181`. |
| **B27** | **Firmware** | Main controller broadcasts pack SOC over CAN to drive the 4-LED gauge. |
| **B28** | **Gap → Closed** | Added **`100 Ω` base resistor + `BZT52C5V1` / `1N4148` E-B transient clamp** (16 small passives/board) across every `PBSS5240T` to protect `V_EBO` during pack short-circuit transients. |
| **Torque** | **Closed** | Removed liquid thread-locker; use non-serrated M6 flange nuts + Belleville washers dry at **5–6 N·m**.


---

## 2. Revised Bill of Materials (Realistic 1k–5k Volume Pricing, Excluding Cells)

Prices reflect realistic 1k–5k volume distributor/factory estimates for safety-certified components. **Delta** shows the line-item change from the original `$983.03` BOM.

### A. Main Unit — `$992.20` (Original: `$477.35` | Delta: `+$514.85`)

| Section | Item | Status | Qty | Unit (USD) | Ext. (USD) | Delta (USD) | Candidate Part / Spec |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **Battery stage** | MOSFET, battery side (250 V) | Changed | 24 | 2.80 | 67.20 | +28.80 | `IRFP4332PbF` / `IXFH120N25T` (250 V, ≤20 mΩ, TO-247; 2// per pos) |
| Battery stage | Bootstrap gate driver, battery side | Changed (S20) | 6 | 0.85 | 5.10 | -1.50 | `2ED2182S06F` (650 V, 2.5 A; non-isolated, timed by battery MCU) |
| Battery stage | MOSFET, rail side (650 V) | Repriced | 12 | 3.20 | 38.40 | +15.60 | `IPW65R080CFD7A` / `STW48N60DM6` (650 V, ≤80 mΩ, fast diode) |
| Battery stage | Isolated dual gate driver, rail side | Changed (S20) | 6 | 2.20 | 13.20 | +9.60 | `UCC21520DW` (5.7 kVrms reinforced) + isolated bias supply |
| Battery stage | Power transformer, 4 kW (`n=4.1`) | Repriced | 3 | 28.00 | 84.00 | +57.00 | Custom PQ65 ferrite, TIW reinforced, 60 A litz, small gap (S7) |
| Battery stage | Series inductor (`3.0 µH` bat eq.) | Repriced (S8) | 3 | 6.50 | 19.50 | +15.00 | Custom `50 µH` rail-side, 18 A RMS / 28 A peak, Sendust/PQ40 |
| Battery stage | DC-blocking film cap set (pri+sec) | Changed (S7) | 3 | 7.50 | 22.50 | +18.00 | Pri `2× 20 µF 250 V` + Sec `2× 2.2 µF 630 V` MKP (`B32674`) |
| Battery stage | Battery-side HF DC-link film cap | **Added** (S6) | 6 | 4.20 | 25.20 | +25.20 | `40 µF 250 V` MKP DC-link (`C4AQ` / `MKP1848`; 2/stage, ≥25 A RMS) |
| Battery stage | Bulk capacitor, battery side | Repriced | 12 | 1.30 | 15.60 | +4.80 | `470 µF 160 V` 105 °C low-ESR (Nichicon `UHE` / Rubycon `BXC`) |
| Battery stage | Stage current sensor (DC Hall) | Changed (S7/8) | 3 | 2.20 | 6.60 | +4.80 | `TMCS1100A2` / `ACS733-65AB` (rail-side; detects DC flux walk) |
| Battery stage | Per-stage fast DC fuse + holder | **Added** (S3) | 3 | 4.50 | 13.50 | +13.50 | Bussmann `FWH-80B` / Littelfuse `MEV80` (`80 A, 150 V+ DC`) |
| Battery stage | Main battery contactor `K_BAT` | **Added** (#1) | 1 | 32.00 | 32.00 | +32.00 | Hongfa `HFE82V-200` (200 A cont., 450 V DC break, safety-loop driven) |
| Battery stage | Pre-charge (`K_PRE`, `R_PRE`, lockout) | **Added** (S5) | 1 | 10.00 | 10.00 | +10.00 | `30 A` DC relay + `33 Ω 50 W` pulse WW (`THS5033RJ`) + rev-pol lockout |
| Battery stage | Battery-bus 125 V OV trip/clamp | **Added** (S5) | 1 | 2.50 | 2.50 | +2.50 | `1.5KE130A` TVS array + 125 V hardware latch comparator |
| Battery stage | Copper bars for battery path | Repriced (S22) | 1 | 10.00 | 10.00 | +4.00 | Custom tin-plated C11000 copper busbar set, 200 A rated |
| Battery stage | Battery input terminals | Kept | 2 | 1.50 | 3.00 | 0.00 | M8 brass stud assembly |
| **DC Rail** | Buffer caps (`2S8P = 4,800 µF/630 V`) | Changed (S10) | 16 | 3.10 | 49.60 | +11.20 | `1,200 µF 315 V` 105 °C snap-in (Nichicon `LGG` / NCC `KMR`, 3.2 A) |
| DC Rail | Film capacitor, HF rail | Changed (S11) | 6 | 1.80 | 10.80 | +6.80 | `10 µF 630 V` MKP DC-link (TDK `B32774` / Kemet `C4AQ`) |
| DC Rail | Balance, bleed & 490 V OVP clamp | Changed (S10) | 1 | 3.50 | 3.50 | +3.00 | `4× 47 kΩ 1 W` balance/bleed + 490 V trip + `20 Ω 50 W` dump |
| **Solar inputs** | PV DC isolator switch (2-string) | **Added** (#17) | 1 | 16.00 | 16.00 | +16.00 | 4-pole `500–1000 V DC 25 A` rotary isolator (IMO `SI25` / Santon) |
| Solar inputs | Boost inductor | Repriced | 2 | 16.00 | 32.00 | +21.00 | Custom `0.8 mH 20 A RMS / 28 A sat` Sendust/Kool-Mu toroid |
| Solar inputs | Boost switch | Repriced | 2 | 2.80 | 5.60 | +2.60 | Infineon `IKW50N65H5` (650 V 50 A IGBT, TO-247) |
| Solar inputs | Boost diode (upgraded to 30 A) | Changed (S22) | 2 | 3.20 | 6.40 | +3.60 | `IDH30G65C6` / `C3D30065D` (650 V 30 A SiC Schottky) |
| Solar inputs | Bypass diode | **Removed** | 0 | — | 0.00 | -1.00 | Removed (energized rail passively & bypassed `R_iso` check) |
| Solar inputs | PV gPV fuses + rev-pol clamp | **Added** (S23) | 2 | 3.50 | 7.00 | +7.00 | `25 A 600 V DC` gPV fuse + holder + `STTH30R06` reverse clamp |
| Solar inputs | Low-side gate driver, dual | Repriced | 1 | 0.50 | 0.50 | +0.15 | TI `UCC27524A` (5 A dual low-side) |
| Solar inputs | Input film capacitor | Repriced | 4 | 1.80 | 7.20 | +2.40 | `10 µF 630 V` MKP |
| Solar inputs | Current sensor | Repriced | 2 | 1.80 | 3.60 | +1.00 | Allegro `ACS724LLCTR-30AB` (30 A isolated Hall) |
| Solar inputs | Surge protection set | Repriced | 2 | 2.50 | 5.00 | +3.00 | `550 V DC` Type-II MOV + GDT + thermal disconnect |
| Solar inputs | Panel connector pair | Repriced | 2 | 2.50 | 5.00 | +2.00 | Stäubli MC4-Evo2 panel-mount pair |
| Solar inputs | Insulation test (`R_iso`) circuit | Repriced | 1 | 3.50 | 3.50 | +1.50 | `AQV258` HV PhotoMOS + precision HV divider |
| **Output/HERIC** | HERIC IGBTs (H4 `2//` + S5/S6) | Changed (S1) | 10 | 3.60 | 36.00 | +15.60 | `IKW75N65EL5` / `FGH75T65SHD` (650 V 75 A w/ fast diode, TO-247) |
| Output/HERIC | Isolated dual gate drivers | Changed (S1) | 3 | 2.20 | 6.60 | +1.20 | `UCC21520DW` + isolated bias (replaces 3 bootstrap + 2 neutral) |
| Output/HERIC | Split filter inductors (`L_L`, `L_N`) | Changed (S1) | 2 | 22.00 | 44.00 | +24.00 | Custom `0.35 mH 55 A RMS / 90 A sat` (replaces 3 leg inductors) |
| Output/HERIC | AC filter capacitor (X2) | Changed | 2 | 1.80 | 3.60 | 0.00 | `5 µF 310 V AC` X2 MKP (`10 µF` total; TDK `B32924`) |
| Output/HERIC | Precision AC shunt + iso amp | **Added** (S13) | 1 | 5.50 | 5.50 | +5.50 | `1 mΩ 5 W` low-TCR shunt + `AMC1301DWV` (DC injection <20 mA) |
| Output/HERIC | Per-output current sensors | Repriced | 3 | 2.40 | 7.20 | +3.30 | Allegro `ACS772LCB-050B` (50 A isolated Hall) |
| Output/HERIC | Load-shedding relays (`K_L1–K_L3`) | **Added** (#3) | 3 | 3.20 | 9.60 | +9.60 | Hongfa `HF105F-4` / `HF161F` (`20 A`, `30 A`, `40 A` 250 V AC, NO) |
| Output/HERIC | Output fuses + holders (AC/DC) | Changed (S2) | 3 | 2.50 | 7.50 | +5.10 | `16 A`, `20 A`, `32 A` `500 V AC/DC` ceramic `10×38 mm` + holders |
| Output/HERIC | Per-output EMI filters (3×) | **Removed** | 0 | — | 0.00 | -7.50 | Consolidated into common 63 A AC bus filter (Y-cap ≤13.6 nF) |
| Output/HERIC | Output terminal block set | Repriced | 1 | 4.50 | 4.50 | +0.50 | 3× L, N, PE 63 A barrier block |
| **Grid input** | Grid relays (`2× L + 2× N`) | Changed (S4) | 4 | 6.80 | 27.20 | +16.20 | Hongfa `HF167F/12-1H` (90 A, 250 V AC solar-grade, NO) |
| Grid input | Off-grid N-PE bond relay (`K_NPE`) | **Added** (S4) | 1 | 4.50 | 4.50 | +4.50 | Omron `G7L-2A` / Hongfa `HF161F-W` (30 A + aux status sense) |
| Grid input | Relay PWM hold & weld-sense | **Added** (#4) | 1 | 2.50 | 2.50 | +2.50 | `DRV110`/MOSFET coil economizer + dual-side voltage dividers |
| Grid input | Grid-side HRC fuse + holder | **Added** (S4) | 1 | 5.50 | 5.50 | +5.50 | `63 A 500 V AC` `22×58 mm` gG fuse + holder (Mersen/Bussmann) |
| Grid input | Grid current sensor | Repriced | 1 | 2.80 | 2.80 | +1.00 | Allegro `ACS772LCB-100B` (100 A Hall) |
| Grid input | Surge protection set | Repriced | 1 | 2.50 | 2.50 | +1.30 | `2× 320 V AC` 20 mm MOV + GDT + thermal disconnect |
| Grid input | AC bus EMI filter (63 A, ≤13.6 nF Y) | Repriced (S24) | 1 | 14.00 | 14.00 | +8.00 | Custom 63 A nanocrystalline CM choke + X2 + `≤13.6 nF` Y2 caps |
| Grid input | Inrush limiter + bypass relay | Repriced | 1 | 3.00 | 3.00 | +1.50 | `22 Ω` power resistor/NTC + 20 A bypass relay |
| Grid input | Earth-leakage sensor (RCMU) | Repriced | 1 | 22.00 | 22.00 | +16.00 | VAC `T60404-N4646-X662` / Bender `RCMB121` (AC+DC, IEC 62109-2) |
| Grid input | Grid terminal block | Repriced | 1 | 3.00 | 3.00 | +0.50 | 63 A, `16–25 mm²` terminal block |
| **Control/safe** | Main control MCU | Repriced | 1 | 5.80 | 5.80 | +0.30 | `STM32G474RET6` (HRTIM for HERIC + 2× MPPT) |
| Control/safe | Battery-side MCU (upgraded) | Changed (S20) | 1 | 5.20 | 5.20 | +2.40 | `STM32G474CET6` (HRTIM times all 6 DAB bridges directly) |
| Control/safe | Digital isolator (reinforced) | Repriced | 3 | 1.60 | 4.80 | +2.40 | TI `ISO7741FDWR` (5 kVrms, 8 mm creepage) |
| Control/safe | CAN transceiver, module bus | Repriced (B22) | 1 | 0.90 | 0.90 | +0.50 | TI `TCAN1042HGV` (±70 V fault) + `PESD2CAN` |
| Control/safe | Isolated CAN, display (reinforced) | Changed (#12) | 1 | 2.50 | 2.50 | +1.30 | TI `ISO1042BDWVR` (5 kVrms reinforced, 8 mm creepage) |
| Control/safe | Battery shunt + directional amp | Repriced (B2) | 1 | 6.00 | 6.00 | +1.50 | `100 µΩ 300 A` manganin shunt + `INA240A2` |
| Control/safe | Voltage sensing networks | Repriced | 1 | 5.50 | 5.50 | +2.50 | HV 1% resistor dividers + `AMC1311`/op-amps (incl. pre/post relay) |
| Control/safe | Temperature sensors | Repriced | 8 | 0.20 | 1.60 | +0.40 | `10 kΩ` NTC (heatsink, transformers, inductors) |
| Control/safe | HW safety loop, trip & watchdog | Changed (S12) | 1 | 4.50 | 4.50 | +3.30 | Dual loop window comp, directional inhibit, toggling alive pump, AC DC/OV trip, gate-`VCC` latch |
| Control/safe | Memory (calibration/logs) | Repriced | 1 | 0.40 | 0.40 | +0.10 | `W25Q32` / `AT24C256` |
| Control/safe | Reverse-polarity red LED | **Removed** | 0 | — | 0.00 | -0.20 | Replaced by active contactor reverse-polarity lockout |
| Control/safe | Small passives & drive clamps | Repriced (S12) | 1 | 22.00 | 22.00 | +4.00 | Lot (includes gate/sense clamps) |
| **Aux supplies** | Main supply, battery-fed (fused) | Changed (S3) | 1 | 8.50 | 8.50 | +3.00 | 40 W reinforced flyback (downstream of `K_BAT`) + `2 A 150 V DC` fuse |
| Aux supplies | Start-up supply, rail/grid | Changed (#20) | 1 | 6.50 | 6.50 | +2.50 | Mandatory 15 W `85–500 V DC` reinforced flyback (`LNK6777`) |
| Aux supplies | Local regs + iso 5 V display rail | Changed (#12) | 1 | 4.50 | 4.50 | +2.00 | 5 V / 3.3 V bucks + 1 W reinforced isolated 5 V DC/DC (`REM1`) |
| **Mech/cool** | Main PCB | Repriced | 1 | 45.00 | 45.00 | +7.00 | 4-layer, 2 oz Cu, `400×350 mm`, FR4 CTI ≥600 V |
| Mech/cool | Heatsink (1.3 kW forced-air) | Repriced (#14) | 1 | 42.00 | 42.00 | +24.00 | Custom bonded-fin / tunnel aluminium extrusion (`≤0.04 °C/W`) |
| Mech/cool | Fans (120 mm w/ tach) | Changed (S23) | 2 | 8.50 | 17.00 | +10.00 | `120×38 mm` ball-bearing 3/4-wire tach (Delta `AFB1212` class) |
| Mech/cool | Insulating pads, clips, screws | Repriced | 1 | 7.00 | 7.00 | +2.00 | Reinforced TO-247 alumina/Sil-Pad + spring clips |
| Mech/cool | Enclosure | Repriced | 1 | 55.00 | 55.00 | +10.00 | Powder-coated sheet steel w/ dust filters |
| Mech/cool | Internal wiring, glands, labels | Repriced | 1 | 12.00 | 12.00 | +2.00 | UL silicone harness, glands, hazard/torque labels |
| **Subtotal** | **Main Unit** |  |  |  | **992.20** | **+514.85** |


---

### B. Battery Module (1 of 4) — `$69.73` each / `$278.92` for 4 (Original: `$48.42` / `$193.68` | Delta: `+$85.24`)

| Section | Item | Status | Qty | Unit (USD) | Ext. (USD) | Delta/bd (USD) | Candidate Part / Spec |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **Board** | Module PCB (split 2-layer) | Repriced | 1 | 11.00 | 11.00 | +2.00 | 2-layer FR4 (split into 2 standard-panel halves; 8 mm iso slots) |
| **Electronics** | Cell monitor IC (pre-prog OTP) | Repriced (B10) | 1 | 3.20 | 3.20 | +0.70 | TI `BQ7695202PFBR` (includes LFP OTP fixture programming) |
| Electronics | Module MCU | Kept (B23) | 1 | 1.90 | 1.90 | 0.00 | `STM32G0B1KBT6` (`SW1` on `PB5`, `10 kΩ` PD on `PA14`) |
| Electronics | Active 8 MHz CMOS oscillator | **Added** (B17) | 1 | 0.45 | 0.45 | +0.45 | `ECS-2520MV-080-BN-TR` (8 MHz ±50 ppm -> `PC14` `HSEBYP`) |
| Electronics | Isolated CAN (8 mm reinforced) | Changed (B16) | 1 | 2.50 | 2.50 | +1.30 | TI `ISO1042BDWVR` (SOIC-8 wide, 5 kVrms, 8.0 mm creepage, ±70 V) |
| Electronics | Dual safety-loop PhotoMOS SSR | Changed (B2) | 2 | 0.65 | 1.30 | +1.18 | Toshiba `TLP241AF(D4,LF1)` (8.0 mm creepage, 5 kVrms; CHG + DSG) |
| Electronics | Dual AND gate + alive watchdog | Changed (B2/9) | 1 | 0.20 | 0.20 | +0.11 | `SN74LVC2G08DCUR` + `BAT54S`/`10 nF`/`100 kΩ` (replaces 3× `BSS138`) |
| Electronics | Remote/local wake circuit | **Added** (B11) | 1 | 0.30 | 0.30 | +0.30 | `LTV-817M` / `TLP385` (8 mm) + `BAT54C` + `10 kΩ` into `TS2` |
| Electronics | Balancing PNPs + B-E clamps | Changed (B28/29) | 8 | 0.18 | 1.44 | +0.48 | `PBSS5240T` (PNP, SOT-23) + `100 Ω` + `BZT52C5V1`/`1N4148` E-B clamp |
| Electronics | Balancing resistors | Repriced (B19) | 16 | 0.08 | 1.28 | +0.32 | `16 Ω 2 W` 2512 (capped at 3 concurrent cells = 5.0 W in OTP) |
| Electronics | Reversed-cell LEDs + resistors | **Removed** (B4) | 0 | — | 0.00 | -0.24 | Replaced by pre-mate polarity check at arming plug `J10` |
| Electronics | Sense RC filter (flex-term MLCC) | Changed (B20) | 8 | 0.08 | 0.64 | +0.10 | `100 Ω` + `220 nF 50 V X7R` flex-term (`Murata GCJ188`; no Schottkys) |
| Electronics | PCB 1206 sense fuses (11×) | **Removed** (B1) | 0 | — | 0.00 | -0.88 | Moved to 125 V DC inline fuses at the cell-stud ring lugs |
| Electronics | Cell-can NTCs + RC/ESD clamps | Changed (B1/25) | 3 | 0.45 | 1.35 | +0.90 | `10 kΩ` Kapton-insulated cell-can NTC + `1 kΩ` + `100 nF` + `BAT54S` |
| Electronics | LEDs, button, 5-pin SWD (`J3`) | Repriced (B23) | 1 | 0.45 | 0.45 | +0.05 | 6× LED, `SW1` (`PB5`), 5-pin `J3` (DNP/bench w/ `NRST` + `1 kΩ` `R17`) |
| Electronics | Keyed 10-pin arming header `J10` | **Added** (B4) | 1 | 1.10 | 1.10 | +1.10 | Molex Micro-Fit 3.0 `43045-1012` header + mating plug |
| Electronics | Keyed 8-way data conn + bus TVS | Changed (B2/22) | 2 | 1.05 | 2.10 | +1.20 | Molex Micro-Fit 8-way (Key A IN / Key B OUT) + `PESD2CAN` + `SMBJ5.0A` + `10 µF` |
| Electronics | Supply BJT, `R3`/`C3` & passives | Changed (B21) | 1 | 1.60 | 1.60 | +0.40 | `BCP56`, `BAS21`, `220 Ω 1 W` `R3`, `4.7 µF 0805` `C3`/`C4`, EOL `1 kΩ` (×2), `PA14` PD |
| **Power path** | Link bars | Repriced | 7 | 1.50 | 10.50 | +1.40 | Flexible tin-plated copper, 72 mm pitch, 2 mm thick |
| Power path | Module terminal bars | Repriced | 2 | 2.00 | 4.00 | +0.40 | Custom tin-plated copper |
| Power path | Fused sense/supply leads (lug) | Changed (B1/12) | 10 | 0.55 | 5.50 | +4.40 | Cut-to-length leads w/ inline `125 V DC 300 A IR` fuse (`0251`, 2 A `S0`, 1 A `S1–8/P+`) at ring lug |
| Power path | Flange nuts + Belleville washers | Changed (#16) | 16 | 0.12 | 1.92 | +0.64 | M6 non-serrated flange nut + stainless Belleville washer (5–6 N·m dry) |
| Power path | Keyed 200 A power conn w/ HVIL | Changed (S5) | 2 | 6.50 | 13.00 | +4.00 | Amphenol SurLok Plus / Degson 200 A ESS receptacle w/ HVIL pilot |
| **Mechanical** | Vented UL 94 V-0 PC cover | Repriced (B19) | 1 | 4.00 | 4.00 | +1.00 | Vented UL 94 V-0 polycarbonate cover + standoffs |
| **Subtotal** | **1 Battery Module** |  |  |  | **69.73** | **+21.31** |  |
| **Subtotal** | **4 Battery Modules (×4)** |  |  |  | **278.92** | **+85.24** |


---

### C. Pack and Display — `$488.10` (Original: `$312.00` | Delta: `+$176.10`)

| Section | Item | Status | Qty | Unit (USD) | Ext. (USD) | Delta (USD) | Candidate Part / Spec |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **Battery pack** | Module frames + thermal barriers | Changed (#17) | 4 | 28.00 | 112.00 | +40.00 | End plates, threaded rods, epoxy-glass + ceramic/mica inter-cell barriers |
| Battery pack | Fire-rated metal pack enclosure | **Added** (#17) | 1 | 75.00 | 75.00 | +75.00 | Powder-coated 1.5 mm steel 4-module cabinet (IEC 62619 containment) |
| Battery pack | Module-to-module HVIL jumpers | Changed (S5) | 3 | 12.00 | 36.00 | +9.00 | `50 mm²` cable + 200 A keyed HVIL plugs both ends |
| Battery pack | Main battery cables w/ HVIL | Changed (S5) | 2 | 18.00 | 36.00 | +4.00 | `50 mm²`, 1.5 m, 200 A keyed HVIL plug one end + M8 lug |
| Battery pack | Shielded 8-wire data cables | Changed (B2/22) | 4 | 2.20 | 8.80 | +4.80 | 8-cond shielded twisted-pair, Molex Micro-Fit Key A-to-B |
| Battery pack | Main battery fuse + holder | Repriced (S3) | 1 | 32.00 | 32.00 | +4.00 | `200 A, ≥250 V DC, ≥20 kA AIC` (Bussmann `170M` / Littelfuse `MEV200`) |
| Battery pack | DC MCCB (2-pole, ≥15–20 kA AIC) | Repriced (S3) | 1 | 85.00 | 85.00 | +40.00 | Noark `Ex9BP` / CHINT `NM8N-250DC` (`250 A, ≥150 V DC, ≥15 kA AIC`) |
| Battery pack | Contact paste & torque paint | Changed (#16) | 1 | 3.00 | 3.00 | -1.00 | Conductive paste + witness paint (**liquid thread-lock removed**) |
| **Display unit** | 10.1-inch ESP32-P4 touch board | Kept | 1 | 85.00 | 85.00 | 0.00 | Waveshare `ESP32-P4-WIFI6-Touch-LCD-10.1` |
| Display unit | CAN transceiver & cable | Repriced | 1 | 1.80 | 1.80 | +0.30 | `TCAN1042` + shielded 4-wire cable (isolation sits on main board) |
| Display unit | Memory card & RTC battery | Kept | 1 | 4.00 | 4.00 | 0.00 | Industrial microSD + CR2032 |
| Display unit | External Wi-Fi antenna | Kept | 1 | 1.50 | 1.50 | 0.00 | 2.4 GHz SMA bulkhead antenna |
| Display unit | Bezel, mounting frame, 2 m cable | Kept | 1 | 8.00 | 8.00 | 0.00 | Custom bezel + hardware |
| **Subtotal** | **Pack and Display** |  |  |  | **488.10** | **+176.10** |


---

## 3. Total Cost Roll-Up & Delta Decomposition

| Assembly | Original BOM (USD) | Revised BOM (USD) | Net Delta (USD) |
| --- | --- | --- | --- |
| Main unit | 477.35 | 992.20 | +514.85 |
| Battery modules (×4) | 193.68 | 278.92 | +85.24 |
| Pack and display | 312.00 | 488.10 | +176.10 |
| **Grand Total (excl. 32 cells)** | **983.03** | **1,759.22** | **+776.19 (+79.0%)**


The **`+$776.19`** delta splits into two roughly equal parts—which explains why this total lands above the `$1,350–$1,500` rough estimate in `findings.md`:

* **Realistic repricing & upsizing of originally underpriced/undersized parts (`≈ +$415`):** PQ65 transformers (`+$57`), DC MCCB (`+$40`), thermal-barrier frames (`+$40`), 1.3 kW heatsink/fans (`+$34`), battery/rail MOSFETs (`+$44`), HERIC/solar magnetics (`+$45`), RCMU + 63 A EMI filter (`+$24`), plus realistic volume quotes on passives, PCB, and enclosure.
* **Net new safety & architecture hardware (`≈ +$361`):** Steel IEC 62619 pack enclosure (`+$75`), `K_BAT` contactor + `K_PRE` + 125 V OV + 3× stage fuses (`+$58`), battery HF film caps + dual blocking caps (`+$43`), grid neutral relays + `K_NPE` + 63 A fuse + PWM/weld (`+$29`), 4× module board upgrades (`+$59` net across 4 boards for dual PhotoMOS, `ISO1042DWV`, inline 125 V lug fuses, HVIL connectors, active oscillators, B-E clamps), PV isolator + PV fuses (`+$23`), `K_L1–K_L3` load relays + DC fuses (`+$15`), `AMC1301` DC-injection shunt (`+$6`), and HVIL/8-wire cabling (`+$18`), offset by removing the 3 per-output EMI filters and PV bypass diodes (`-$8.50`).

If this is a **personal stationary build** housed in an existing steel rack/cabinet (omitting the `$75` metal pack enclosure) and capped at **450 V PV strings** (saving `~$18` on rail capacitors), the revised BOM drops to **`~$1,666`**. For a commercial product, keep every line above and budget SMT/THT assembly, conformal coating, and certification lab fees separately.
