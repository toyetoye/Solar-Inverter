# Red-team review 2: battery module board

Independent review by a fresh AI reviewer that was given the review pack and the monitor chip datasheet, on 2026-12-04. Reproduced as received; line numbers refer to the reviewer's text copy of TI datasheet SLUSE13B. The designer's verdict on each finding is in `findings.md`.

Nothing in `/home/user/solar-inverter` was modified. Datasheet line numbers refer to `/tmp/claude-0/-home-user/5cc38eef-59dc-55e4-9834-dfb60b042b52/scratchpad/ds/bq.txt` (SLUSE13B). "Memory" means a datasheet not in the files; "web" means a search snippet I could not open in full (TI E2E returned 403).

Net conventions used below: B(n) is the fused lead node, VC(n) the chip pin node, R(n) the 100 Ω input resistor, Q(n) the balancing FET of cell n.

---

### Findings, most serious first

**1. Unfused conductors run from 280 Ah cell studs to the board**
- **Severity:** critical
- **Where:** J100–J191 leads, F100–F191, TH1–TH3 leads
- **What is wrong:**
  - The fuse sits at the board end of each lead, so the lead itself (ring to 2×2 mm pad) is unprotected.
  - A chafed or detached lead touching a neighbouring bar shorts one cell through about 3 mΩ (cell ≤0.25 mΩ per the LF280K spec, plus about 1.7 mΩ for 50 mm of 0.5 mm² wire and a contact). That is roughly 1 kA; across the module it is 29 V.
  - A flexible lead soldered to an SMD test pad has no strain relief on a board bolted to cells that move.
  - The three thermistors are "pressed against the bars" and wired straight to chip pins and GND with no fuse or resistor. An insulation failure puts up to 29 V, from a kA source, on a pin rated VREG18 + 0.3 V (line 580) through a thin wire.
- **Fix:** Put the fuse (or a fusible link wire) at the ring. Use a crimped, strain-relieved harness connector on the board. Use lug-type NTCs with rated insulation plus a series resistor (about 1 kΩ) and a clamp at each TS pin.
- **Confidence:** high

**2. One loop for charge and discharge faults makes the pack lock itself out**
- **Severity:** critical (will not work in normal use)
- **Where:** Q2/Q3 in series (DDSG, DCHG), LOOP_A/B
- **What is wrong:** Any charge-side fault also blocks discharge, and the reverse.
  - Below 0 °C the charge under-temperature fault trips (LF280K charging range is 0 to 55 °C, discharge down to −20 °C). The loop opens and the house loses power while discharge is still allowed.
  - A single cell reaching the over-voltage limit at end of charge also stops discharge.
  - After a cell under-voltage trip the loop stays open, so the battery stage cannot recharge the pack. The boards keep drawing current (finding 11), so recovery is not assured.
- **Fix:** Separate charge-permit and discharge-permit signals. With six wires, one option is two optos in anti-parallel on the same pair, with the main board alternating loop polarity. Otherwise keep the loop for hard faults only and send permits another way.
- **Confidence:** high on the logic; medium on which protection maps to which pin (general BQ769x2 behaviour)

**3. What an open loop does in hardware is not defined, and there is no disconnect**
- **Severity:** question / critical
- **Where:** safety loop to main board; "the battery stage is the disconnect"
- **What is wrong:**
  - If only the battery-side bridge is gated off, its body diodes still rectify whenever the high-voltage bridge switches and rail ÷ turns ratio exceeds pack voltage. Example: an 80 V pack with the 380 V minimum rail and a 4.2:1 ratio gives 90 V, so charging continues uncontrolled.
  - The high-voltage bridge belongs to the other microcontroller.
  - Nothing can stop under-voltage drain from the boards and the battery-side auxiliary supply.
- **Fix:** The loop must remove gate-drive power from both bridges in hardware, with no software in the path. Add an under-voltage latch-off for the auxiliary supplies, or a contactor.
- **Confidence:** medium (main board not shown)

**4. A reversed cell is not protected; it overstresses the chip and turns on the balancer of the good cell below**
- **Severity:** major
- **Where:** D1x2, R1x0, Q1x0, per cell
- **What is wrong (cell n reversed, 3.3 V):**
  - Clamp path B(n−1) → R(n−1) → D(n) → R(n) → B(n) carries (3.3 − 0.4)/200 = 14.5 mA.
  - BAT54 forward drop at that current is 0.35 to 0.43 V at 25 °C and more when cold (memory, high). The chip limit is −0.3 V (line 2375).
  - The 1.45 V across R(n−1) pulls VC(n−1) below B(n−1). That is exactly the gate drive for Q(n−1), so the good cell below is discharged at 0.41 A (1.36 W).
  - Q(n)'s body diode conducts (3.3 − 0.65)/8 = 0.33 A (0.87 W in the 8 Ω load, 0.2 W in the SOT-23).
  - F(n−1) carries about 0.77 A, so the 1 A fuse never opens. About 2.5 W continues indefinitely and the reversed cell is drained toward 0.5 V.
- **Fix:** Do not rely on in-circuit reverse tolerance. Use a harness connector and check every pin with a meter before the board is plugged in. If a clamp is kept, use a lower-drop Schottky and re-check leakage.
- **Confidence:** high on the arithmetic

**5. Swapped or mis-landed leads cause sustained overheating that the 1 A fuse does not clear**
- **Severity:** major (fire risk during assembly)
- **Where:** same parts as finding 4, plus F1x0
- **What is wrong:**
  - Two adjacent leads swapped: the pair between them sees −3.3 V (as finding 4). The balancer below turns on across a 6.6 V input, giving 0.83 A and 5.4 W in two 2 W resistors. Its fuse carries about 1.17 A, which a 1 A fuse may never clear.
  - Lead displaced by two cells (−6.6 V): body diode 0.74 A, 4.4 W; LED 31 mA; R1x1 0.14 W in an 0603; R1x0 about 31 mA.
  - Lead displaced by three cells (−9.9 V): 1.14 A, 10.4 W in the 8 Ω pair; LED 53 mA; 0.42 W in the 150 Ω 0603; 0.22 W in each 100 Ω 0603.
  - Forward case: an input reading 6.6 V is the "highest cell", so balancing it gives 0.83 A.
- **Fix:** As finding 4. Also add a firmware rule: no balancing unless all eight readings are plausible. Size R1x1 and R1x0 so the fuse, not the resistor, is the weak point.
- **Confidence:** high

**6. VC0 is not tied to VSS on the board, so arbitrary connection order is not supported**
- **Severity:** major
- **Where:** VC0 / R100 / B0 / D190 / GND; note on the drawing beside D190
- **What is wrong:**
  - Datasheet section 16.3 (lines 4634–4638): "If VC0 is not connected through the series resistor to VSS on the PCB, then cells cannot be connected in random sequence." Table 16-3 says the same. VC0 is rated only VSS − 0.3 V to VSS + 6 V (line 643).
  - Here VC0 reaches VSS only at the stud, or through D190 in one direction.
  - Example: S2 to S8 and P+ attached, S0, S1 and P− not. Board current returns through D190 and the body-diode and LED chain, so VSS sits near B2 + 1.7 V. VC1 and VC2 are then 1.0 to 1.7 V below VSS, with 4 to 11 mA in the substrate diodes. When P− lands, VC0 is left about 7.8 V above VSS.
  - The drawing's claim that D190 holds ground "within 0.3 V" is wrong at board current. At 12 to 27 mA a BAT54 drops 0.4 to 0.5 V, which exceeds the VC0 limit, and nothing reports F191 open.
- **Fix:** Crimp S0 and P− into one ring (and S8 with P+) so they make contact together. Add an anti-parallel pair of 1 A Schottkys between B0 and GND. Better, plug a harness after the studs are done.
- **Confidence:** high on the datasheet rule; medium on the transient magnitudes

**7. Swapped P+ and P− leads turn D190 into a crowbar across the module**
- **Severity:** major
- **Where:** J190/J191, F191, D190, F100
- **What is wrong:** With P− on the +26 V stud, the path is F191 → D190 (forward) → F100 → S0, with a prospective current above 100 A. The BAT54 (0.6 A surge) fails first. If it fails open, every VC pin sits 3 to 26 V below VSS through 100 Ω and the chip is destroyed.
- **Fix:** Make the leads physically unable to swap (length, or a shared ring per finding 6). Use a diode that survives until the fuse clears.
- **Confidence:** high

**8. The loop driver depends on chip settings that are opposite to the power-up defaults**
- **Severity:** major
- **Where:** DCHG/DDSG → Q3/Q2; note 5 on the drawing
- **What is wrong:**
  - This datasheet does not state the polarity (section 12.9). TI's FAQ says the default is active-high, meaning the pin is high when the fault is present, which is the opposite of the design's assumption. The healthy-high option exists (web, medium).
  - The default high level is driven from REG18 (1.6 to 2.0 V, line 994). BSS138 threshold is up to 1.5 V (memory). The datasheet also says REG18 should only drive loads above 1 MΩ (line 3136); R10 and R11 are 100 kΩ.
  - With SRP/SRN grounded the chip always sees zero current. If SLEEP is left enabled it may report the charge FET off and open the loop (medium).
- **Fix:** Set both pin configurations to DCHG/DDSG function, active-low, REG1 drive. TI's low-side application note quotes 0xA2 (web); verify against the reference manual. Disable SLEEP or set it to keep charge on. Bench-test the pin states in reset, shutdown and each fault.
- **Confidence:** medium

**9. Loop faults that fail closed and are never detected**
- **Severity:** major
- **Where:** MCU_OK/Q4, Q2–Q4, U3, cable pins 5 and 6
- **What is wrong:**
  - MCU_OK is a static level, so a hung processor with the pin latched high still reads "alive".
  - A drain-source short on any of Q2–Q4, or a collector-emitter short in U3, silently removes that input.
  - A LOOP to LOOP_RTN short anywhere in the cable bypasses every module downstream.
  - There is no self-test.
- **Fix:** Drive Q4 through an AC-coupled pump from a timer pin (PA2 has TIM15_CH1). Put an end-of-line resistor in the end plug and use a window comparator at the main board. Have each module open the loop at start-up while the main board checks.
- **Confidence:** high

**10. The "independent" protection only exists after the processor has configured the chip**
- **Severity:** major
- **Where:** U1 configuration, BQ_RST net
- **What is wrong:**
  - Settings are in RAM unless written to one-time memory (lines 2288–2297). They are lost on any reset or shutdown.
  - One-time programming needs 10 to 12 V on BAT and ≤45 °C (lines 698–702), which is impossible on a 26 V module.
  - Factory defaults are for a 16-cell lithium-ion pack (memory: over-voltage about 4.3 V, under-voltage and temperature protections off).
  - A glitch on RST_SHUT wipes the settings; its threshold is 0.66 × 1.8 V ≈ 1.2 V (line 868).
  - The loop does open when the chip is unconfigured, which is the safe direction, but the thresholds come from the same firmware they are meant to back up.
- **Fix:** Program and seal the chip on a 12 V fixture before fitting. Have firmware only verify the settings signature. Add 100 nF on BQ_RST.
- **Confidence:** high

**11. No low-power state and no way to wake the chip**
- **Severity:** major
- **Where:** TS2 (not connected), LD (hard-grounded), R9/U3, RST_SHUT
- **What is wrong:**
  - Idle 3.3 V load is about 12 mA (opto 6.4, processor 2 to 3, ISO1050 about 2, one LED 1.2), which is 0.32 W per module from 26 V. After an under-voltage trip that is about 0.29 Ah per day from nearly empty cells.
  - SHUTDOWN can be entered automatically (low BAT, memory error after a watchdog reset, over-temperature; lines 3472–3502) or by the processor holding RST_SHUT high for 1 s, which also kills its own supply.
  - Wake needs TS2 pulled low or LD driven high (line 3486). Neither is wired, so recovery means unbolting P+ on a live stud.
- **Fix:** Add a wake path from the 5 V bus (opto to TS2). Define a firmware storage mode. Cut the opto LED current (finding 14).
- **Confidence:** high on wake; medium on the current estimate

**12. Fuse interrupt and voltage ratings are below the available fault**
- **Severity:** major
- **Where:** F100–F191 (1206, 1 A)
- **What is wrong:**
  - Typical part: 63 V, 50 A breaking (web: Littelfuse 0466001; many 1206 parts are 32 V).
  - A board-internal short across the module gives 29.2 V / (two fuses at about 0.1 Ω plus leads) ≈ 100 to 200 A.
  - Any fault to another module, the data cable or an earthed programmer puts up to 117 V DC across a 63 V part.
- **Fix:** Use a ≥125 V DC fuse with a higher breaking rating, or add about 1 Ω of series resistance per lead. That is tolerable because the chip pauses balancing while measuring.
- **Confidence:** medium (fuse data from a listing)

**13. Seven of eight readings include a link bar; one cell reads differently under load**
- **Severity:** major (wrong reading)
- **Where:** S0–S8 landing points
- **What is wrong:** With nine taps, each link bar and its two bolted joints fall inside one cell's reading. At about 0.1 to 0.2 mΩ and 150 A that is 15 to 30 mV, high on charge and low on discharge. Cell 1 or cell 8, depending on which stud each ring lands on, has none. Inconsistent landing gives one cell two links.
- **Fix:** Specify the stud for every ring. Or use the spare inputs as Kelvin taps (section 10.1.2 supports this; 8 cells plus 7 links fits 16 inputs). Or balance and judge limits only at low current.
- **Confidence:** medium (link resistance assumed)

**14. Open-wire detection is not in the settings list**
- **Severity:** major
- **Where:** note 5 on the drawing; chip section 12.11
- **What is wrong:** With an open lead the 220 nF capacitors hold the node (lines 3290–3291) and the two neighbours' input currents cancel. An over-charged cell can be hidden behind a plausible mid-point reading.
- **Fix:** Enable the periodic open-wire check.
- **Confidence:** high

**15. Opto current transfer limits loop current; the LED runs at 6.4 mA continuously**
- **Severity:** major / question
- **Where:** R9, U3
- **What is wrong:** LED current is (3.0 − 1.4 − 0.1)/330 = 4.5 mA minimum, 6.4 mA typical. Ungraded LTV-817 transfer is 50% minimum at 5 mA and 5 V (web). After saturation, temperature and ageing derating, only about 0.5 mA of loop current is safe. Four saturation drops are in series.
- **Fix:** Specify rank C or D, set loop current ≤0.5 mA, and state the receiver threshold.
- **Confidence:** medium

**16. Isolation distances are not derived, and the stated 8 mm cannot be met**
- **Severity:** question
- **Where:** U4, U3, note 6 on the drawing
- **What is wrong:** ISO1050DUB gives 6.1 mm clearance and 6.8 mm creepage (web, TI datasheet). LTV-817S gives 7.0 mm minimum (web). Neither reaches 8 mm. For 117 V DC alone, about 2 to 4 mm suffices (memory, low). 8 mm only matters if the pack is not treated as isolated from the mains.
- **Fix:** State what the bus is referenced to and the insulation class, then choose the package (ISO1050DW is 8 mm) to suit.
- **Confidence:** medium

**17. CAN runs from the internal oscillator**
- **Severity:** minor / major
- **Where:** U2 (no crystal; PC14/PC15 free)
- **What is wrong:** HSI16 is about ±1 to 2% over temperature (memory, medium). Typical bit timing needs about ≤1% between nodes.
- **Fix:** Add a crystal or resonator.
- **Confidence:** medium

**18. Balancing gate drive is thin, and the drawing names the wrong FET**
- **Severity:** minor
- **Where:** Q110–Q180
- **What is wrong:**
  - Gate voltage = Vcell × 100 / (200 + R(CB)), with R(CB) 15/28/46 Ω (line 1381). That gives 1.34 to 1.53 V at 3.3 V and 1.40 to 1.60 V at 3.45 V.
  - SSM3J328R is specified at 88.4 mΩ at 1.5 V with threshold up to 1.0 V (web). Against an 8 Ω load that is workable.
  - The symbol is AO3401A, which is specified only from 2.5 V and would not switch reliably.
  - SSM3J328R is SOT-23F; the footprint is SOT-23.
- **Confidence:** high

**19. Adjacent cells cannot balance together, and the heat figure is low**
- **Severity:** minor
- **Where:** balancing scheme, R1x2/R1x3, TH3
- **What is wrong:** With two adjacent internal switches on, the drop in the shared resistor cancels and only the upper FET turns on. Heat is 1.67 W per cell at 3.65 V, so 6.7 W for four cells rather than 5.5 W, under a polycarbonate cover. TH3 must not be configured as a cell sensor.
- **Confidence:** high

**20. A shorted filter capacitor, clamp diode or FET balances a cell permanently**
- **Severity:** minor
- **Where:** C1x0, D1x2, Q1x0
- **What is wrong:** A short puts 200 Ω across the cell and the R(n) drop turns Q(n) on at 0.43 A. Cracked capacitors are likely on a 576 mm board. The cell reads 0 V, so the fault is flagged, but nothing can stop the drain.
- **Fix:** Soft-termination capacitors, or two in series.
- **Confidence:** high

**21. Supply chain details**
- **Severity:** minor
- **Where:** R3, C3, CP1
- **What is wrong:** At REG1's short-circuit limit of 80 mA (line 1074), R3 dissipates 1.4 W in a 0.5 W part. C3 at 2.2 µF nominal sits against a 1.8 µF minimum (line 982). The charge pump must be disabled with CP1 tied to BAT (line 4851).
- **Confidence:** high

**22. Data cable side has no protection**
- **Severity:** minor
- **Where:** C9, U4, R13, J1/J2
- **What is wrong:** There is only 100 nF on the 5 V bus, so hot-plug ringing can exceed ISO1050 VCC2 (6 V absolute maximum, memory). There is no surge protection or common-mode choke beside 150 A conductors. R13 is 0603. J1 and J2 are identical, so IN and OUT can be swapped.
- **Confidence:** medium

**23. Processor pin details**
- **Severity:** minor
- **Where:** U2 PA8, PA14, J3
- **What is wrong:**
  - PA8 (BUTTON) is UCPD1_CC1. With pin 19 floating it may carry a pull-down after reset until firmware sets UCPD1_STROBE (web, ST forum).
  - PA14/BOOT0 is on a bare header pin with no external pull-down.
  - NRST is not on J3.
  - I2C on the BQ7695202 has CRC enabled (line 263).
- **Confidence:** medium

**24. Programming header**
- **Severity:** minor (the designer already flags the potential)
- **Where:** J3
- **What is wrong:** Module 4's ground is about 88 V from pack negative. An earthed programmer puts that across F191, a 63 V part.
- **Fix:** Use a firmware loader over CAN.
- **Confidence:** high

**25. Thermistor inputs**
- **Severity:** minor
- **Where:** TS1, TS3, HDQ
- **What is wrong:** There are no capacitors (the datasheet suggests under 4 nF, line 4080) on pins rated ±1 kV HBM (line 673). There are only two cell sensors for eight cells.
- **Confidence:** high

**26. Indicator LEDs**
- **Severity:** minor
- **Where:** D1x1
- **What is wrong:** They sit in continuous reverse bias at up to 3.65 V for life, and they light during partial connection (finding 6), which misleads the builder.
- **Fix:** Add a series diode.
- **Confidence:** medium

**27. Charge gauge has no data source on this board**
- **Severity:** question
- **Where:** D22–D25, SRP/SRN
- **What is wrong:** There is no current measurement, so the gauge must come from the main board. LFP voltage alone will not give it.
- **Confidence:** high

---

### Designer's claims checked and found correct

- All 48 monitor chip pin numbers match Table 6-1.
- Cells on inputs 1 to 7 and 16, with VC8–VC15 shorted to VC7, follows Table 16-3 (cells 1, 2 and 16 always used).
- Unused pins: SRP/SRN to VSS, CP1 to BAT, and CHG, DSG, PCHG, PDSG, FUSE, REG2, CFETOFF, DFETOFF and TS2 floating all follow Table 16-3. Avoiding a thermistor on TS2 is right (line 3488).
- PACK through 10 kΩ to the top of the stack and LD to VSS is the datasheet's own recommendation (lines 4063–4064). This answers "to verify" item 4.
- R2 (10 MΩ, BREG to VSS), C2 (22 nF, within 15 to 27 nF) and separate diodes D1 and D2 are per lines 4591, 1032 and 4050.
- BQ7695202 starts with REG1 at 3.3 V; the plain part does not (line 263).
- The 0.1 A balancing limit and −0.3 V input limit are the absolute maximums (lines 653, 2375).
- 100 Ω and 220 nF are within the recommended 20 to 100 Ω and 0.1 to 1 µF.
- About 15 mA internal and 0.41 A external balancing current is right, and 1.3 V on the gate is the right order (1.34 to 1.6 V).
- The chip pauses balancing while measuring the balanced cell and its neighbours (lines 3992–3994), so lead and fuse drops do not corrupt readings.
- Autonomous balancing uses non-adjacent cells only (line 3977).
- The 3.3 V budget is about 12 mA idle and under 30 mA worst case against 45 mA (line 1048). Q1 dissipates about 0.4 W.
- Supply drain is equal across the eight cells; leakage paths are in the microamp range.
- Separate supply leads do avoid a few millivolts of error on cells 1 and 8.
- The loop is open at power-up and during processor or chip reset (R10–R12; pins high-impedance).
- A reversed cell lights its LED at about 9 mA.
- The 1 A fuses carry normal balancing current (≤0.46 A).
- STM32 pins are correct: FDCAN1 on PB8/PB9, I2C1 on PB6/PB7, SWD on PA13/PA14, NRST on pin 6. No dual-bonded pin is used.
- U3, U4, Q1, BSS138 and diode pinouts and orientations are correct (memory).

### Sources consulted online

- [TI E2E FAQ: do DCHG and DDSG follow the CHG and DSG driver states](https://e2e.ti.com/support/power-management-group/power-management/f/power-management-forum/1237508/faq-bq76952-do-the-dchg-and-ddsg-signals-on-the-bq769x2-follow-the-chg-and-dsg-fet-driver-pin-states)
- [TI E2E FAQ: how SHUTDOWN mode works](https://e2e.ti.com/support/power-management-group/power-management/f/power-management-forum/1273424/faq-bq76952-how-does-shutdown-mode-work)
- [TI application note SLUAA84](https://ti.com/document-viewer/lit/html/SLUAA84)
- [Toshiba SSM3J328R](https://toshiba.semicon-storage.com/ap-en/product/mosfet/detail.SSM3J328R.html)
- [TI ISO1050 datasheet](https://ti.com/lit/gpn/ISO1050)
- [Lite-On LTV-8x7 datasheet](https://www.mouser.com/catalog/specsheets/Lite-On_LTV-8x7%20series.pdf)
- [Littelfuse 0466001.NR listing](https://www.digikey.nl/en/products/detail/littelfuse-inc/0466001-NR/521337)
- [ST community: PB15 behaviour and the UCPD dead-battery pull-down](https://community.st.com/stm32-mcus-products-25/behavior-of-pb15-during-first-boot-cc2-dead-battery-vs-spi2-mosi-stm32g071cbu6-160037)
