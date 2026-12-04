# Outside review: GPT

Received 2026-12-04. Reformatted for reading; the wording is the reviewer's. Lines in bold italics are the owner's follow-up prompts. The designer's verdict on each point is in `findings.md`. The reviewer's final spreadsheet and design document were not supplied, so only its summary of them appears here.

---

1. **Severity:** critical
   **Where:** §1 battery disconnect and precharge, §3 `Cin`, §4 main battery fuse and DC breaker.
   **What is wrong and why:** Disabling the DAB leaves the battery connected to all three primary bridges and their input capacitors. The specified 12 × 470 µF is 5.64 mF and stores 38.5 J at 116.8 V. Closing onto a discharged bank makes inrush depend on the battery and wiring impedance. A shorted primary MOSFET can create a pack short when its complementary switch turns on. A cell overvoltage can occur at a charge current far below the 200 A fuse rating.
   **Suggested fix.** Install normally open, bidirectional DC-rated pack interruption with independent BMS actuation, monitored precharge, weld detection and lockable service isolation. Prove safe response to a welded contact and coordinate the pack fuse, breaker and stage branch protection against the prospective DC fault current and circuit time constant.
   **Confidence:** high.

2. **Severity:** critical
   **Where:** §1 PV boost stages and 380–470 V rail, §4 boost and bypass diodes, eight 500 V rail capacitors.
   **What is wrong and why:** The diode paths can feed the rail from PV with both boost gates off. A string can pull the rail toward its cold open-circuit voltage, above the 470 V control ceiling. At the stated 500 V string limit there is effectively no margin to the capacitor rating. The 4.48 mF bank has only \(½C(500^2-470^2)=65.2\) J of headroom, or 5.4 ms at a 12 kW surplus after load rejection or loss of the battery sink.
   **Suggested fix.** Specify cold-corrected string limits and a rail voltage with transient and lifetime margin. Use a boost design whose allowed string envelope fits that rail, or a buck-boost stage with positive input blocking. Provide independently actuated PV interruption, fast hardware rail overvoltage protection and a verified path for source energy delivered before interruption.
   **Confidence:** high.

3. **Severity:** critical
   **Where:** §1 software load shedding and shared neutral, §4 output IGBTs and 12/16/32 A fuses.
   **What is wrong and why:** Gate inhibit leaves antiparallel diodes, the switched neutral and, on output 3 with grid relays closed, a direct mains feed. With a shorted high-side device and neutral still commutating, a 470 V rail can apply 0/470 V on alternate half cycles. A 1 kW, 230 V resistive load would see about 332 V RMS and draw only 6.3 A RMS, below every listed fuse rating.
   **Suggested fix.** Add independent output DC/overvoltage detection that trips a rated disconnect. Use monitored output or transfer contacts wherever shedding is specified to make an outlet dead. Prove that downstream protection clears faults with the inverter’s limited fault current in island mode.
   **Confidence:** high.

4. **Severity:** critical
   **Where:** §1 grid connection across the 6 kW output and shared neutral, §4 two HF167F-class relays.
   **What is wrong and why:** The pack gives no pole-level one-line, weld detection or independent transfer interlock. Closing onto a live, unsynchronized output can parallel two voltage sources. On loss of mains, an energized island can persist until detected and physically separated. Two contacts controlled by a common failure path do not establish redundancy. Hongfa’s 90 A rating is for specified resistive duty, and the auxiliary contact is optional.
   **Suggested fix.** Define the grid-parallel, bypass and island states and the required line and neutral switching for the target earthing system. Independently drive and monitor the isolation channels. Qualify the exact relay for hot make/break, inrush and endurance. Implement and test synchronization, loss of mains, reconnection, voltage/frequency protection, DC injection, harmonics and any import/export limits required by the utility. [Hongfa HF167F](https://www.hongfa.com/product/power-relay/HF167F) · [IEC 62116 islanding test](https://webstore.iec.ch/en/publication/6479) · [GB G99 example](https://www.ena-eng.org/ena-docs/index?Action=ViewDetail&EID=102105)
   **Confidence:** high for the design gaps. Connection requirements depend on the market.

5. **Severity:** critical
   **Where:** §2 `DCHG`, `DDSG`, `MCU_OK`, Q2–Q4, U3, `LOOP_A`, `LOOP_B` and `LOOP_RTN`.
   **What is wrong and why:** TI lists `DCHG` and `DDSG` as unused at default configuration `0x00`. When selected with default polarity, they assert high when the respective driver is disabled. Q2 and Q3 require high for permission. A frozen-high MCU leaves Q4 enabled. A shorted Q2 or Q3 defeats its respective trip, and a short across U3 or the loop wiring can bypass a module. The pack also omits the far-end loop closure and receiver specification.
   **Suggested fix.** Program and read back the fault-output function, active-low fault polarity, drive level and protection masks. Use an external timed heartbeat and a supervised loop that detects opens and shorts, including the end termination. Prove permission drops on reset, power loss, stale data and the stated single faults, and hardwire the resulting trip to pack interruption. [TI BQ76952 Technical Reference Manual, §§6.5 and 13.3.2](https://www.ti.com/lit/ug/sluuby2b/sluuby2b.pdf)
   **Confidence:** high.

6. **Severity:** critical
   **Where:** §2 U1 `Vcell Mode`, `SRP`/`SRN`, `TS_A`–`TS_C`; §4 100 µΩ pack shunt.
   **What is wrong and why:** This wiring uses BQ channels 1–7 and 16, requiring `Vcell Mode = 0x807F`. Default `0x0000` treats all 16 inputs as cells. The default COV threshold is approximately \(86\times50.6\text{ mV}=4.35\) V, above the LF280K’s 3.65 V limit. CUV and temperature protection need explicit enabling. TS3 and HDQ need configuration for the fitted sensors. `SRP` and `SRN` are both grounded, so U1 cannot detect pack overcurrent or short circuit from the separate shunt.
   **Suggested fix.** Release a production-programmed, read-back-verified protection image. Include cell masks, voltage and temperature limits with error and delay budgets, sensor fault behavior and the output fault masks. Add independent bidirectional hardware pack-current detection with a direct trip path. Hold permission off until configuration and measurements are valid. [TI BQ76952 Technical Reference Manual, §§13.3–13.4](https://www.ti.com/lit/ug/sluuby2b/sluuby2b.pdf) · [EVE LF280K version B specification](https://www.battery-germany.de/wp-content/uploads/2022/02/LF280K-280Ah-Product-Specification-Version-B.pdf)
   **Confidence:** high.

7. **Severity:** critical
   **Where:** §2 D112–D182, Q110–Q180, R100–R180 and the reversed-cell LEDs.
   **What is wrong and why:** A reversed 2.5–3.65 V cell drives roughly 10–16 mA into the clamp through two 100 Ω resistors. BAT54WS allows up to 0.40 V at 10 mA and 0.50 V at 30 mA. The BQ input’s reverse differential absolute maximum is 0.30 V. On cell 1, a clamp across the inputs also leaves their voltages relative to `VSS` uncontrolled. Each balance PFET’s body diode provides another reversal path through 8 Ω, roughly 0.2–0.4 A, below the 1 A fuse rating. The LED has no control over either path.
   **Suggested fix.** Mechanically prevent reversed assembly and interlock pack enable on signed cell-voltage and wiring checks. Qualify clamps for both differential and pin-to-`VSS` limits, including partial attachment, and add reverse blocking to the balance branch. [Diodes Inc. BAT54WS datasheet](https://www.diodes.com/datasheet/download/BAT54WS.pdf#page=2) · [TI BQ76952 absolute maximum ratings](https://www.ti.com/lit/ds/symlink/bq76952.pdf#page=8)
   **Confidence:** high.

8. **Severity:** critical
   **Where:** §2 J100–J191, F100–F191 and J3 SWD; §1 module covers and jumpers; §4 pack reverse-polarity indicator.
   **What is wrong and why:** The stud-to-PCB leads are live ahead of their fuses. A pigtail short can bypass the PCB fuse, and “1 A fast, 1206” specifies neither DC breaking capacity nor maximum arc voltage. The upper module spans 87.6–116.8 V relative to pack negative at full charge. A battery-powered laptop can still bridge a pack node through attached equipment. A reversed main lead can expose the DAB bridges and polarized input bank before the indicator can prompt intervention.
   **Suggested fix.** Put qualified DC branch protection at the taps and prove interruption of credible intra- and inter-module faults. Provide finger-safe covers, restrained leads, interlocked or no-load mating, hardware polarity verification before connection, and service-rated isolated programming and probing.
   **Confidence:** high.

9. **Severity:** major
   **Where:** §1 transformerless PV and switched neutral, §4 PV insulation-test circuit, grid-port leakage sensor, SPDs and PV connectors.
   **What is wrong and why:** With neutral earth-referenced, neutral commutation can step the PV/rail common-mode voltage by nearly the rail voltage. Array and filter capacitance then drive \(C\,dV/dt\) current through earth. The startup insulation check and grid-port sensor leave island-mode PV earth-fault coverage unproven. A series PV arc can persist below normal string current. The generic MOV/GDT and “MC4-compatible” entries establish neither surge coordination nor a qualified connector pair.
   **Suggested fix.** Design the grid and island earthing states together, including any required interlocked neutral–earth bond and continuous PE. Model and measure leakage with realistic array capacitance. Provide appropriately placed all-mode residual-current and PV insulation monitoring, self-test and physical interruption. Address DC arc detection for the target market, and select coordinated PV SPDs and matched connectors. Change the common-mode topology if leakage cannot be controlled. [IEC 63112 PV earth-fault protection](https://webstore.iec.ch/en/publication/59647) · [IEC 63027 PV DC arc equipment](https://webstore.iec.ch/en/publication/27362) · [Stäubli connector cross-mating guidance](https://www.staubli.com/us/en/electrical-connectors/industries/renewable-energy/cross-connection.html)
   **Confidence:** high for the coverage gap, medium for leakage magnitude pending layout and array data.

10. **Severity:** major
    **Where:** §1 shared 50 Hz neutral leg, §4 four neutral IGBTs and AC filter inductors.
    **What is wrong and why:** The three in-phase branch currents add to 52.2 A RMS and 73.8 A peak at 12 kW and unity power factor. At the same real power and 0.8 lagging PF on all branches, they add to 65.2 A RMS and 92.2 A peak, with about 55 A flowing at the voltage zero crossing. That is when the neutral leg commutates. The listed 75 A device class and two parallel parts per position establish neither hot current sharing nor safe commutation.
    **Suggested fix.** Rate the outputs in VA with defined PF, crest factor and overload limits. Size and independently protect the neutral switches, diode paths, conductors and terminals for summed peak and RMS current. Prove sharing and commutation at reactive and nonlinear loads, including one output shed while the others run.
    **Confidence:** high.

11. **Severity:** major
    **Where:** §1 63 A grid input and 6 kW charger leg, §4 0.7 mH/28 A inductor and current sensors.
    **What is wrong and why:** A 63 A service at 230 V is 14.49 kVA. The 6 kW leg requires 26.1 A RMS at 230 V and 29.0 A RMS, 41.0 A peak, at 207 V even before charger losses and switching ripple. That exceeds a 28 A continuous inductor rating if that is what the BOM means. A 380 V average rail can fall to about 369 V on ripple, only 11 V above the 358 V peak of a 253 V grid before filter and control headroom.
    **Suggested fix.** Publish separate pass-through, rectifier and aggregate grid limits. Enforce branch and total limits, including low-line charger derating and simultaneous loads. Specify inductor thermal and saturation currents, demonstrate active-rectifier control margin at high line and rail trough, and test dead-battery mains startup and inrush.
    **Confidence:** high for the arithmetic, medium for the inductor margin until its rating and low-line operating envelope are specified.

12. **Severity:** major
    **Where:** §4 rail capacitor bank, $0.50 discharge resistor set and 650 V switching devices.
    **What is wrong and why:** With the bank buffering the full 100 Hz power ripple of a 12 kW, 50 Hz unity-PF load, 4.48 mF gives approximately 22.4 Vpp and 22.3 A RMS at 380 V, or 18.1 Vpp and 18.1 A RMS at 470 V. The low-rail case means 2.79 A RMS per can with perfect sharing, before switching ripple. The bank stores 560 J at 500 V. An illustrative passive 500-to-60 V discharge in 60 s needs at most 6.32 kΩ and starts near 40 W. The BOM specifies neither discharge performance nor a semiconductor overshoot budget.
    **Suggested fix.** Select capacitors for ripple spectrum, sharing, tolerance, temperature, lifetime and voltage. Specify and test the discharge circuit with each source isolated and a failed discharge path where required. Verify switch overshoot and clamp energy at maximum bus voltage and fault current. [TDK example 560 µF/500 V capacitor](https://product.tdk.com/en/search/capacitor/aluminum-electrolytic/snap_multi_large/info?part_no=B43547A6567M060)
    **Confidence:** high under the stated ripple assumption.

13. **Severity:** major
    **Where:** §1 12 kW rating, §3 80 V full-power row, §4 160 A battery bar, DAB input capacitors and magnetics.
    **What is wrong and why:** Three stages delivering 4 kW each to the rail leave zero allowance for AC-stage loss at 12 kW battery-only AC output. Even using the pack’s provisional 181 W loss per stage gives \( (12{,}000+3\times181)/80=156.8\) A before AC losses. At 92% battery-to-AC efficiency the draw is 163 A. The stated 23.8 A RMS input ripple per stage is 5.95 A per 470 µF can with equal sharing. The 62 µH rail-side inductor stores about 11.6 mJ at the reported 81.2 A primary peak referred through 4.2:1.
    **Suggested fix.** Close the power and thermal budgets at minimum battery voltage and maximum ambient, including fan failure. Resize or derate the converter and battery path, select capacitors with verified ripple sharing and life, and qualify the transformer and inductor for flux, saturation, insulation and hot loss.
    **Confidence:** high for the rating conflict. The provisional loss and ripple inputs need validation.

14. **Severity:** major
    **Where:** §3 `dab.cir.tmpl` and the full- and light-load result tables.
    **What is wrong and why:** The netlist uses 10 mΩ per battery-side switch position. The comment’s two 12 mΩ devices in parallel give 6 mΩ, a difference of about 30 W for the two-device conduction path at 61.2 A RMS. Applying the netlist’s switch and winding resistances to the 80/380 V RMS currents gives about 141 W before dead time and diode conduction. The 181 W table entry is about 40 W higher, close to the loss in `Rbat` alone, which the stated loss definition excludes. Ideal single-phase-shift arithmetic gives −207 W at 117/470 V and −1°, where the table says +400 W. The 200 ns dead time equals 3.6°, so signed waveforms are essential at that point. The table’s charge cases cover only 90, 100 and 112 V.
    **Suggested fix.** Supply the missing runner, instantiated decks and waveforms. Reconcile actual bridge phase, signed port powers and component losses. Measure both current extrema and all switch turn-ons. Rerun charge and discharge at the endpoints with nonlinear device models, real parasitics, capacitor loss, magnetics and gate timing. Then test three stages on a dynamic rail with PV, grid and output controls, including phase shedding, BMS trips and load rejection.
    **Confidence:** high for the arithmetic and coverage gaps. These checks use the supplied template and tables. The generated runs were unavailable for replay.

15. **Severity:** major
    **Where:** §2 Q110–Q180, R100–R180 and R112–R183.
    **What is wrong and why:** Two 100 Ω input resistors and a typical 28 Ω internal balance switch produce only \(100/(200+28)\times V_\text{cell}\), about 1.10–1.60 V of gate drive. AO3401A on-resistance is guaranteed starting at 2.5 V of drive, and the named Toshiba alternative starts at 1.5 V. The 8 Ω branch reaches 0.456 A and 1.67 W at 3.65 V. Four branches dissipate 6.66 W before internal losses. A shorted PFET can discharge its cell continuously below the 1 A fuse threshold, even with the pack disconnected.
    **Suggested fix.** Use a drive circuit with guaranteed on/off behavior across voltage and temperature, gate transient protection and a separate local means of interrupting a stuck balance branch. Qualify resistor and PCB temperature under the cover, adjacent-channel balance restrictions and protection measurement delays. [TI balancing application note](https://www.ti.com/lit/an/sluaa81a/sluaa81a.pdf) · [AO3401A datasheet](https://www.aosmd.com/res/datasheets/AO3401A.pdf) · [Toshiba SSM3J328R](https://toshiba.semicon-storage.com/us/semiconductor/product/mosfets/detail.SSM3J328R.html)
    **Confidence:** high.

16. **Severity:** major
    **Where:** §2 `SENSE0`–`SENSE8`, `PWR_N`, F191, D190, C110–C180, U1 `LD` and `TS2`.
    **What is wrong and why:** An open F191 can let module return current flow through D190 and the bottom sense lead, defeating its Kelvin connection. The input capacitors and attached clamp and balance paths change the response to an open sense lead. TI’s periodic open-wire stimulus relies on configured protections and thresholds to act. Separately, `LD` is grounded and `TS2` is unconnected, leaving no demonstrated wake path after BQ shutdown. Energizing the inverter’s rail startup supply does not solve that.
    **Suggested fix.** Supervise both supply leads and every sense lead, and latch the pack open on an invalid channel within a measured fault-response time. Add a qualified wake path for each module. Require valid readings and documented cell recovery conditions before enabling any charge from PV or grid. [TI Technical Reference Manual, §5.3.24](https://www.ti.com/lit/ug/sluuby2b/sluuby2b.pdf#page=51) · [TI stacked monitor wake guidance](https://www.ti.com/document-viewer/lit/html/SLVAFQ7/GUID-4F544C14-8D7D-461A-9C6F-84617FA03D33)
    **Confidence:** high for the circuit paths, medium for specific open-wire detection latency.

17. **Severity:** major
    **Where:** §2 U1/U2/U4, `REGIN`, `+3V3`, `+5V_BUS`, C3–C9, J1/J2 and JP1.
    **What is wrong and why:** The BQ7695202 starts with 3.3 V REG1 configured and uses I²C CRC. The pack gives no cold-start or brownout evidence for the Q1 preregulator. REG1 is specified to 45 mA. At that current R3 dissipates 0.446 W against a 0.5 W nominal rating, and Q1 dissipates approximately 0.59 W at 29.2 V. C3 must retain at least 1.8 µF effective capacitance. The entire `+3V3` net has only 3.4 µF nominal, below ST’s depicted 4.7 µF bulk plus 100 nF at U2. U4’s bus side requires 4.75–5.25 V with up to 73 mA dominant supply current per transceiver. The DBOM and netlist do not identify the bus supply or its drop budget.
    **Suggested fix.** Qualify REG0 startup, hot load and short-fault dissipation or use a separately regulated supply. Give U2 its specified local decoupling, implement BQ CRC, and specify the protected bus supply and two physical-end terminations. PB8/PB9 and PB6/PB7 are valid CAN and I²C choices for the stated U2. Qualify oscillator error at the selected rate and keep the ISO1050 link within its classical CAN timing limits. [TI BQ76952 datasheet](https://www.ti.com/lit/ds/symlink/bq76952.pdf) · [ST STM32G0B1 datasheet](https://www.st.com/resource/en/datasheet/stm32g0b1kb.pdf) · [TI ISO1050 datasheet](https://www.ti.com/lit/ds/symlink/iso1050.pdf)
    **Confidence:** high for the device requirements, medium for startup behavior.

18. **Severity:** major
    **Where:** §1 LF280K ratings, cell terminals and compression frame; §2 TH1–TH3; §3 90 V SOC assumption.
    **What is wrong and why:** A 32S LF280K pack is 102.4 V nominal, 116.8 V at 3.65 V/cell, and 28.672 kWh nominal. At 90 V under load the mean is 2.8125 V/cell. That establishes neither SOC nor the weakest cell voltage. Bar-mounted NTCs can miss cell-body temperature. An EVE-authored LF280K version C drawing specifies 6 N·m maximum pole torque. The pack’s 8 N·m assembly setting has no demonstrated applicability to the exact welded stud. A 100 µΩ joint dissipates 2.56 W at 160 A.
    **Suggested fix.** Release the exact cell revision and terminal construction. Set independent per-cell voltage and temperature limits plus temperature-dependent current limits from that revision. Sense cell bodies and critical joints. Qualify the torque window, joint drop, retention, compliant compression, vent clearance and propagation containment over life. [EVE LF280K version C specification, supplier-hosted copy](https://www.docanpower.com/index.php?download_id=6&product_id=511&route=product%2Fproduct%2Fdownload#page=23) · [EVE LF280K version B specification](https://www.battery-germany.de/wp-content/uploads/2022/02/LF280K-280Ah-Product-Specification-Version-B.pdf)
    **Confidence:** high for the voltage and joint arithmetic, medium for the applicable torque and charge envelope until the delivered cell revision is confirmed.

19. **Severity:** major
    **Where:** §1 insulation scheme and display, §4 DAB transformer, flyback, drivers, sensors, heatsink and PCB.
    **What is wrong and why:** There is no insulation schedule tracing PV, mains, rail, battery, PE and accessible circuits through every barrier. Component withstand figures cannot establish working insulation, creepage, clearance or touch current for the assembled product. The pack also lacks a product-level single-fault and battery abuse test plan. These are release blockers under the requested standards.
    **Suggested fix.** Produce a barrier and fault matrix with working and impulse voltages, insulation class, switching stress, pollution degree, material group and altitude. Include production dielectric tests, PE continuity, touch current, stored energy, abnormal operation and pack short, overcharge and propagation tests. Confirm locally adopted IEC 62109-1/-2 editions and transition dates with the certifier. Map IEC 62477-1 to applicable converter requirements and IEC 62619 and IEC 63056 to the assembled stationary battery. [IEC 62109-1:2026](https://webstore.iec.ch/en/publication/86154) · [IEC 62109-2](https://webstore.iec.ch/en/publication/6471) · [IEC 62477-1](https://webstore.iec.ch/en/publication/28936) · [IEC 62619](https://webstore.iec.ch/en/publication/64073) · [IEC 63056](https://webstore.iec.ch/en/publication/29224)
    **Confidence:** high for the missing evidence. The applicable editions and market-specific tests depend on the installation and approval route.

20. **Severity:** major
    **Where:** §4 $983.03 BOM, particularly the rail capacitors, $9 DAB transformers and $1.50 grid inrush assembly.
    **What is wrong and why:** The line extensions sum to $477.35 + 4 × $48.42 + $312.00 = $983.03. The rail-cap allowance is $4.80 each. A published US price for the matching TDK example is $11.30 at 1,008 units, adding $52 for eight before lifetime qualification. Its 2.95 A rating is already close to the calculated 2.79 A per can. The custom magnetics and grid inrush assemblies have no quoted construction or verified duty. The BOM omits actuated battery protection and precharge, fault-rated PV and AC isolation, monitored contacts, and the required pack barriers and containment.
    **Suggested fix.** Quote exact, qualified part numbers at the production volume and obtain custom quotes against released magnetics, inrush and protection specifications. Include assembly, production testing and compliance costs in the cost model. [TDK capacitor specification](https://product.tdk.com/en/search/capacitor/aluminum-electrolytic/snap_multi_large/info?part_no=B43547A6567M060) · [Mouser US capacitor pricing](https://www.mouser.com/en/c/passive-components/capacitors/aluminum-electrolytic-capacitors/aluminum-electrolytic-capacitors-snap-in/?capacitance=560+uF&voltage+rating+dc=500+VDC)
    **Confidence:** high for the arithmetic and omissions, medium for the eventual production cost.

21. **Severity:** minor
    **Where:** §2 D1 and D2 `BAS21` with `D_SOD-323` footprints.
    **What is wrong and why:** Plain Nexperia BAS21 is SOT-23. A generic BAS21 order cannot establish fit or pin mapping for the listed SOD-323 land pattern.
    **Suggested fix.** Release an exact SOD-323 orderable with verified cathode/anode mapping and electrical ratings, or change the footprint to match the specified device. [Nexperia BAS21](https://www.nexperia.com/product/BAS21) · [onsemi SOD-323 BAS21 variant](https://www.onsemi.com/pdf/datasheet/bas21ht1-d.pdf)
    **Confidence:** high.

**Tests required before connecting a battery, solar string or utility grid**

- On current-limited cell simulators, inject reversal, every sense and supply lead open or cross, NTC open and short, programming errors, brownout, frozen MCU and safety-loop faults. Measure the trip time and prove the physical disconnect opens.
- With a protected DC emulator, verify polarity rejection, precharge, weld detection, input and rail discharge, hardware trips, load rejection and loss of the battery sink. Qualify DC interruption and pack abuse separately in a suitably equipped lab.
- With PV and grid simulators, exercise cold-Voc maximum, gate-off PV feed, earth leakage and fault detection in every mode, welded relay, unsynchronized closure, loss of mains, reconnect and output backfeed.
- Run dielectric, impulse, PE continuity, touch-current and EMC pre-compliance tests. Thermal-soak the pack joints, capacitors, magnetics, shared neutral and protection hardware at electrical limits, including fan loss and reactive or nonlinear loads.

		***Turn this review into a lowest-cost redesign that closes the critical findings. Show the revised power one-line and specify the battery-monitor changes by part and net.***

Use **one 12 kVA inverter bridge, a fixed 430 V DC rail, two buck-boost PV trackers, and a one-way grid charger**. Keep the three priority outputs as switched branches on a common AC bus. Keep the 63 A grid connection for direct bypass, with break-before-make transfer between grid and inverter.

This is the lowest-cost architecture I would take to quotation while retaining the 500 V cold-Voc limit, the three outputs and up to 6 kW of grid charging. It uses open-transition transfer, supports zero export by construction, and charges from the grid only in bypass. The cost tradeoffs are a brief interruption on transfer and factory-matched battery modules with offline balancing.

## Revised power one-line

```text
PV1 ± ─ DC service switch / SPD / OCP* ─ KPV1 ─ blocking buck-boost MPPT ─┐
PV2 ± ─ DC service switch / SPD / OCP* ─ KPV2 ─ blocking buck-boost MPPT ─┤
                                                                        │
32S BAT+ ─ FPACK ─ service disconnect ─ [KB+ || (FPRE–KPRE–RPRE)] ─┐     │
32S BAT− ───────── same two-pole disconnect ─ SH1 ─ KB− ────────────┴─────┤
                                          fused LV branches → 3× DAB ↔ │
                                                                        │
GRID L,N ─ 63 A input protection / EMI ─ KG0 ─┬─ KPFC + inrush control   │
                                             │     → diode bridge/PFC ──┤
                                             │                          │
                                             │                 430 V DC LINK
                                             │             HW OV trip / dump
                                             │                 service bleed
                                             │                          │
                                             │              single H-bridge
                                             │                  + split LC
                                             │                          │
                                             │                        KINV0
                                             │                          │
                                             └─ KGRID ─┐      ┌────── KINV
                                                       └──────┴── AC LOAD BUS
                                                                  ├─ QO1–KO1 → 2.5 kVA
                                                                  ├─ QO2–KO2 → 3.5 kVA
                                                                  └─ QO3–KO3 → 6.0 kVA
```

`KGRID` and `KINV` are the two sides of the monitored open-transition transfer. `KG0` and `KINV0` give each source a second independent interruption path. `*` Select PV overcurrent protection from the permitted array configuration and prospective reverse current. PE runs continuously to chassis and output earths. Define neutral switching and the island neutral–earth bond for the installation’s earthing system.

- **Battery interruption.** `KB+` and `KB−` are independently driven, normally open DC contactors. Each must interrupt the full pack voltage and specified current in either direction. Size them initially in the ≥150 V DC, ≥200 A hot class, then verify actual interruption and fuse coordination. Either contactor breaks the battery circuit after the other welds. A welded `KPRE` is still isolated by `KB−`. Hardware polarity detection, the two BMS permits, pack-current trip, service interlock and contact feedback control a latched shutdown. A trip inhibits DAB gates and drops all three coils.
- **Precharge.** Start with `RPRE = 2 × 48 Ω` pulse-rated resistors in series. With the original 5.64 mF DAB input bank, initial current is 1.22 A at 116.8 V and the normal pulse is 38.5 J. With +20% capacitance, reaching a 5 V differential takes about 2.05 s. One shorted resistor leaves 48 Ω and limits initial current to 2.43 A. Prove polarity and contact state, close `KB−` and `KPRE`, require the expected voltage rise and a measured closing differential, then close `KB+` and prove `KPRE` open before enabling PWM. Size the branch for a stalled precharge and enforce a hardware timeout. Verify the final closing differential against allowable contact inrush.
- **PV and rail.** Use a two-switch noninverting buck-boost per string. `QBUCK` is a high-side MOSFET with its body diode pointing **toward the PV input**, followed by the inductor and the boost output diode. Retain the low-side boost switch, add the buck catch diode and delete the original bypass diode. Gate inhibit blocks forward feed. The output diode blocks rail backfeed. Independently trip the rated `KPV` on overvoltage, reverse current or an earth fault. If `QBUCK` shorts, `KPV` still breaks that string’s supply. If `KPV` welds, the healthy `QBUCK` still blocks forward feed. Supervise PV insulation and residual current in both operating modes, and provide DC arc protection where required. [TI two-switch buck-boost topology](https://www.ti.com/lit/an/slyt584/slyt584.pdf#page=5) · [IEC 63112 PV earth-fault protection](https://webstore.iec.ch/en/publication/59647)
- **Rail overvoltage.** With 4.48 mF, the first-order 100 Hz ripple at 12 kW is about 20 Vpp and 19.7 A RMS. At −20% capacitance it rises to about 25 Vpp. Use **455 V hardware source inhibit, 465 V dump turn-on and 490 V maximum transient** as prototype targets. At minimum capacitance there is only 43 J between 465 V and 490 V. A single 9 kW PV path persisting for 30 ms delivers 270 J. Size the dump from the permitted string short-circuit current and measured opening time, including the other converters’ turn-off energy. Give the dump branch its own fault protection and provide a separate service discharge path. Release the capacitor bank only after worst-case voltage, ripple and lifetime are demonstrated.
- **Grid and output.** In bypass, the grid supplies the load bus and can run the one-way PFC, with charger power reduced by measured total grid current. At 230 V, a 12 kW unity-PF bypass load leaves only **2.49 kVA** on a 63 A input before charger losses. In island mode, `KG0`, `KGRID` and `KPFC` are proven open before the inverter connects. This also separates the non-isolated PFC from the island earthing arrangement. Verify each source’s open state before transfer and latch out on a weld. Use independent post-filter DC/overvoltage detection to trip both inverter isolation devices, with interruption ratings proven for the possible DC fault. Monitor each `KO` and its load-side voltage. If a shed contact welds, open the active upstream source and accept an outage on all three branches. Prove branch fault clearing at the inverter’s minimum available fault current. [IEC 60947-6-1 transfer equipment](https://webstore.iec.ch/en/publication/90494) · [TI inverter common-mode analysis](https://www.ti.com/lit/an/slla498a/slla498a.pdf#page=5)

Rate the branches in **kVA**, with defined inrush and crest-factor limits. At 96% AC-stage efficiency, 12 kW battery-only output requires at least **4.17 kW delivered to the rail per DAB**. At 80 V and 92% overall efficiency it also requires **163 A** at the pack. Requalify the retained DAB design around 4.2–4.3 kW per stage, or derate output. Cell limits take priority as the pack approaches its discharge floor.

## Battery-monitor changes by part and net

| Part or net | Revised connection or function |
|---|---|
| **Q110–Q180, R112–R183, `BAL1`–`BAL8`** | Delete all external balance switches and loads. Disable autonomous and host-commanded internal balancing in the released configuration. Match cells before assembly, trend imbalance in service, and balance or replace modules offline. |
| **D111–D181, R111–R181, D112–D182, D190** | Delete the reversed-cell LEDs, their resistors, the BAT54WS clamps and the alternate return diode. Use keyed cell carriers and captive taps in sealed modules. A guarded fixture must independently measure all eight **signed** adjacent cell voltages, cumulative tap order, stack voltage and supply polarity before it unlocks either monitor connector or the series jumper. Field service replaces the module as a unit. The raw BQ inputs require that assembly interlock. |
| **J100–J191, F100–F191, `SENSE0`–`SENSE8`, `PWR_P`, `PWR_N`** | Put source protection at the guarded busbar taps, ahead of any flying conductor. Give channels A and B their own protected tap branches, including separate top supply and bottom reference branches. Select the protection for actual DC fault voltage, breaking capacity and wire let-through. Replace the old `PWR_N` arrangement with separate `VSS_A`/`VSS_B` returns. Supervise each raw positive supply and bottom-reference continuity, including parasitic powering through the AFE inputs. |
| **U1 BQ7695202, R100–R180, C110–C180** | Retain 100 Ω tap resistors and 220 nF differential filters as the starting circuit. Map `S0_A`–`S7_A` to `VC0`–`VC7`, short `VC8`–`VC15` to `VC7`, and map `S8_A` to `VC16`. Reference `VC0` through its input resistor to the local bottom-reference node at `VSS_A`. Budget the reference-lead drop and make the reference first-mate/last-break. Program and read back **`Vcell Mode = 0x807F`**. |
| **New U5 BQ7694202PFBR** | Add an independent, factory-OTP backup AFE with its own tap filters, supply, thermistors and permit output. Map `S0_B`–`S7_B` to `VC0`–`VC7`, short `VC8`/`VC9` to `VC7`, and map `S8_B` to `VC10`. Program **`Vcell Mode = 0x027F`**. U5 requires no second MCU or field write interface. Both AFEs enforce cell OV, UV, charge/discharge temperature and input validity. |
| **TH1–TH3, `TS_A`–`TS_C`, `TS2_WAKE_A/B`** | Keep U1 `TS1`, `TS3` and `HDQ` as configured thermistor inputs. Put sensors on representative cell faces and at the hottest terminal. Give U5 separately wired cell-body sensors. Add an isolated, normally open sink to each `TS2` for wake. Hold both permits low until initialization and valid measurements are established. A sensor open or short must remove permission. |
| **Q2–Q4, U3, `MCU_OK`, J1/J2 loop pins** | Delete the single static loop. Use two independently driven, isolated, supervised pulse loops with separate forward and return paths and end-of-line signatures. `PERMIT_A` requires U1 `DCHG_OK`, `DDSG_OK`, supply-good and an external window watchdog on a progress-qualified `MCU_HEARTBEAT`. `PERMIT_B` comes directly from U5 hardware protection and its own supply-good circuit. Configure both AFEs for driven-high healthy, low-on-fault outputs, with external pull-downs. **`0xAA`** is the candidate DCHG/DDSG pin configuration. Verify the associated protection masks and virtual FET state during OTP acceptance. Prohibit deep sleep while permitted. Each loop can independently drop one battery contactor and inhibit DAB gates. Prove a short or bypass of either loop cannot satisfy both receivers. |
| **SH1, `SRP`/`SRN`, `PACK_OC_TRIP`** | Keep each module’s `SRP` and `SRN` at its local `VSS`. Kelvin-connect the central 100 µΩ shunt to an independently powered bidirectional hardware trip and a separate telemetry input. At 163 A the shunt signal is 16.3 mV. Route the latched trip directly to the coil and DAB inhibit circuits. Retain local fast trips on each DAB and coordinate with `FPACK`. |
| **D1/D2, Q1, R3, C3/C4, U2, U4 and J3** | Specify a SOD-323 diode with the verified pin mapping, such as `BAS21HT1G`. Retain the low-cost linear preregulator on each AFE with a pulse-rated, flameproof 220 Ω R3 in a suitably derated footprint. Qualify Q1 hot SOA and cold startup. Guarantee at least 1.8 µF effective on `REG18` and provision U2 with local 4.7 µF plus 100 nF. Keep `LD=VSS`, `PACK` via 10 kΩ to the local top supply and `CP1=BAT` with the pump disabled. U2 uses CRC I²C and verifies the U1 image and fresh scans. Keep U4 on a separate regulated `+5V_BUS` with termination at the two bus ends. Guard J3 for rated isolated service access. |

For initial **cell-simulator** bring-up, use nominal COV/CUV of **3.542/2.732 V** on U1 and **3.593/2.682 V** on U5. Set normal charge and discharge control inside the U1 window. Release thresholds and delays only after allocating comparator error, scan time, contact opening time and temperature gradients against the delivered LF280K revision. Enable open-wire checking on both AFEs and prove detection on every tap and supply branch. Fault recovery requires a new start sequence with valid readings and verified open contacts. [TI BQ76952 datasheet](https://www.ti.com/lit/ds/symlink/bq76952.pdf) · [BQ76952 technical reference manual](https://www.ti.com/lit/ug/sluuby2b/sluuby2b.pdf) · [BQ76942 technical reference manual](https://www.ti.com/lit/ug/sluuby1b/sluuby1b.pdf) · [TI TPS3430 window watchdog](https://www.ti.com/product/TPS3430)

The cost savings come from one AC filter and bridge, no dedicated neutral leg, and deleting the high-current balance and reversal-indicator circuits on all four modules. The added cost is concentrated in the second AFE, contactors, precharge, one-way PFC and source protection. The revised BOM has no supplier quotes yet. Before release, prove source and branch weld behavior, reversed and crossed tap rejection, both BMS trip paths, DC fault interruption, and worst-case PV load rejection on current- and energy-limited simulators.

			***Turn the redesign into a revised BOM. Give candidate part numbers, quantities and realistic volume prices, show what was added or removed, and calculate the cost delta from 				the original $983.03. but before we do, The attached file lists what two earlier reviews found (S1 to S24, B1 to B29) and the fix proposed for each. check that these has been 				addressed***

**The redesign has not addressed all 53 findings.** I checked the attachment against the redesign we discussed, treating the attachment’s proposed fixes as proposals. **12 findings are addressed in the design, 6 are superseded by circuit changes, 23 are partial, and 12 are open.** “Addressed” means specified on paper. Hardware verification is still pending.

Four gaps materially affect the revised BOM:

- **S5 — Battery-side overvoltage.** Precharge is specified. The DAB’s low-voltage link still needs a fast hardware trip and a path for stored energy if the battery contactors open during charging. The 5.64 mF bank absorbs only **5.59 J** between 116.8 V and the attachment’s provisional 125 V limit. At 6 kW, that is **0.93 ms**. Add the early-break connector pilot as well.
- **S23 — Reverse PV polarity.** The buck switch’s body diode and catch diode can conduct into a reversed string if `KPV` is closed or welded. Add a hardware polarity permissive before closing `KPV` and prove reverse-fault protection with that contact welded.
- **B20 — Cell drain after shutdown.** A shorted 220 nF sense-filter capacitor can draw **18.25 mA**, about **0.44 Ah/day**, through the two 100 Ω resistors. The tap fuse stays intact and the pack contactors cannot stop the drain. Use two independently placed series capacitors per filter and separately address an internal AFE short.
- **B2 — Charge-only inhibit.** The two BMS loops are redundant whole-pack permits. Both require charge and discharge to be healthy, so a charge-only inhibit can still cut island loads. Define separate routine charge and discharge permissions and retain both hard-trip channels. If operation must continue after a hardware directional fault, specify independently enforced current direction.

## System findings

| ID | Status | What the redesign covers or still needs |
|---|---|---|
| S1 | Partial | The switched neutral is gone. Specify bridge modulation, the permitted wet-array capacitance, and residual-current sensor placement and limits in both modes. |
| S2 | Addressed | Independent DC/OV detection and physical output isolation are specified. A welded branch contact trips the upstream source. Qualify the actual DC interruption duty. |
| S3 | Partial | Dual battery contactors and per-stage fuses are specified. Add the fused always-live auxiliary feed and coordinate pack fuses, branch fuses and contactors against the prospective DC fault. |
| S4 | Partial | Monitored open-transition transfer and redundant source interruption are specified. Freeze the pole wiring, weld feedback and monitored island neutral–earth bond for the installation. |
| S5 | Partial | Precharge is specified. The low-voltage bus still needs hardware overvoltage protection, energy containment and an early-break connector pilot. |
| S6 | Open | Specify DAB input film/electrolytic ripple sharing and stage interleaving. Check one, two and three active stages. |
| S7 | Open | Specify the DC-blocking capacitor arrangement, volt-second balance and saturation protection. |
| S8 | Partial | The 430 V rail and 4.2–4.3 kW stage target are defined. Leakage inductance and tolerance, current-loop limits and hot low-battery capability remain open. |
| S9 | Addressed | The fixed 430 V rail and separate PFC address the original low-rail conflict. Verify PFC headroom at high line and the rail trough. |
| S10 | Partial | The buck-boost stages preserve 500 V cold Voc with a 430 V rail. Select capacitor and switch ratings against worst-case dump behavior, ringing and surge. The 490 V prototype ceiling leaves only 10 V to a 500 V capacitor rating. |
| S11 | Partial | Rail ripple was calculated. Freeze bank quantity, ripple and lifetime ratings, rail-loop bandwidth and allowable 100 Hz battery current. |
| S12 | Partial | The BMS hardware trip is specified. Add independent fail-off gate-drive and coil control for the inverter, PV and PFC stages. |
| S13 | Superseded | The grid-export bridge is gone. Verify one-way charger backfeed under fault and applicable input current symmetry and harmonics. |
| S14 | Partial | Contactors remove DAB standby draw. Set the always-live auxiliary and BMS storage-current budget and low-voltage behavior. |
| S15 | Partial | Branch clearing is required. Specify available fault current versus time, compatible breakers/RCDs and the motor-start envelope. |
| S16 | Partial | Zero-export transfer defines the operating mode. Local charger, transfer and utility requirements remain unresolved. |
| S17 | Addressed | The design has a 63 A direct bypass and a separate charger with a combined import limit. State whether the 6 kW charger rating is measured at AC input, DC link or battery. |
| S18 | Partial | Freeze the target market, adopted standards, insulation schedule and product test scope. |
| S19 | Open | Rerun the DAB and dynamic-rail model with component tolerances, parasitics, saturation, source transitions and load rejection. |
| S20 | Open | Assign one timing master for both bridges of each DAB. Define isolated timing, dead time, loss-of-signal behavior and trip authority. |
| S21 | Open | Revised supplier pricing, custom magnetics quotations and the BOM delta are outstanding. |
| S22 | Partial | The old 6 kW leg’s bypass-diode issue is gone. PV rectifier and reverse-fault duty, hot busbar current and fuse margins still need ratings. |
| S23 | Partial | Cold-charge inhibit, BMS watchdogs and conditional arc protection are specified. Reverse-PV protection, fan-fail derating, enclosure rating and production tests still need definition. |
| S24 | Open | Allocate Y-capacitor and total earth-leakage budgets. TI’s 13.6 nF gives about **0.98 mA at 230 V, 50 Hz** in its reference design. Set this inverter’s budget from its own filters, array capacitance and common-mode waveform. [TI TIDUF64C, §2.3.7.2](https://www.ti.com/lit/pdf/tiduf64) |

## Battery-module findings

| ID | Status | What the redesign covers or still needs |
|---|---|---|
| B1 | Partial | Tap protection moved to the source. Specify harness strain relief, insulated sensor mounts and NTC lead protection. |
| B2 | Open | Redundant loops provide hard shutdown. Direction-specific availability remains unresolved. |
| B3 | Addressed | Each loop independently drops a battery contactor and inhibits DAB PWM. Verify both bridge sides and the welded-contact case. |
| B4 | Addressed | The signed-voltage fixture holds off both monitor connections until polarity is verified. The external balance path is deleted. |
| B5 | Addressed | Captive taps and the fixture’s signed tap-map check address mislanding for sealed modules. Prove forced-miswire rejection. |
| B6 | Addressed | Each `VC0` references its own `VSS` through its input resistor. Show one protected local bottom return per AFE explicitly and budget fuse/contact voltage drop. [TI attachment guidance](https://www.ti.com/lit/ds/symlink/bq76952.pdf#page=70) |
| B7 | Addressed | D190 is deleted and supply polarity is checked before attachment. |
| B8 | Addressed | Fault polarity, pull-downs and OTP readback are specified. Verify the candidate configuration through reset, shutdown and every mapped fault. |
| B9 | Partial | Pulse and end-of-line supervision are specified. Add deliberate dropout testing of every module on both loops to expose latent bypasses. |
| B10 | Addressed | Factory OTP, configuration verification and startup inhibit are specified. Lock down field writes to protection settings. |
| B11 | Partial | Separate isolated `TS2` wake paths are specified. Define storage entry, aggregate standby drain and wake sequencing. |
| B12 | Partial | Source protection is specified. Select exact DC-rated devices for the worst cross-pack fault voltage, breaking capacity and wire let-through. |
| B13 | Open | Define physical Kelvin takeoffs or a validated interconnect-drop correction. Check cell-reading error under charge and discharge. |
| B14 | Addressed | Open-wire checking is specified for both AFEs. Verify worst-case latency for every tap and supply branch. |
| B15 | Partial | The isolated loops replace the old driver. Select isolators and close the drive current, receiver threshold, temperature and aging budgets. |
| B16 | Open | Define the CAN reference and barrier voltage/class. Derive PCB and package clearances for CAN and both safety loops. The existing ISO1050DUB package cannot be credited with 8 mm. [TI ISO1050 insulation data](https://www.ti.com/lit/ds/symlink/iso1050.pdf#page=8) |
| B17 | Open | The retained STM32G0B1 LQFP32 exposes the low-speed crystal pins. It does not expose HSE crystal pins. Prove CAN timing on the internal clock or select a package with HSE. [ST pinouts, figures 3 and 5](https://www.st.com/resource/en/datasheet/stm32g0b1kb.pdf#page=36) |
| B18 | Superseded | External balancing FETs are deleted. |
| B19 | Superseded | All onboard balancing is disabled. The adjacent-cell and resistor-heating issues return if balancing is restored. |
| B20 | Partial | External FET and diode short paths are removed. Filter-capacitor and internal AFE short paths remain. |
| B21 | Addressed | R3 power margin, effective REG18 capacitance and charge-pump disable are specified. Verify hot operation and cold startup. |
| B22 | Partial | Regulated CAN power and termination are specified. Add connector keying, bus-side bulk decoupling and ESD/surge protection. |
| B23 | Open | Freeze the button pin and reset behavior, `PA14` boot configuration and `NRST` routing to J3. |
| B24 | Partial | Guarded isolated SWD addresses the service-access hazard. Specify bench-only loading or a CAN update path compatible with the selected hardware. |
| B25 | Partial | Cell-body and terminal sensing are specified. Add input filtering and lead protection, then verify noise immunity and fault detection. |
| B26 | Superseded | The reverse-warning LEDs are deleted. |
| B27 | Open | Define a valid, timed-out central SOC message for the local gauge or delete that gauge. SOC-based shedding still needs a defined source. |
| B28 | Superseded | The external balance gates that needed protection are deleted. |
| B29 | Superseded | The low-voltage external balance drive is deleted. Offline balancing is the current design choice. |

**Stud torque remains open outside the 53 IDs.** Release a value against the controlled drawing for the delivered welded terminal and verify joint resistance, temperature and retention. The attachment’s proposed 5 N·m is provisional.

**BOM checkpoint.** The definite changes include adding four backup AFEs, dual safety loops, pack contactors and precharge, source transfer hardware and a separate PFC. The redesign also replaces the three inverter outputs with one bridge and removes 32 external balance FETs and 64 balance power resistors. The attachment’s **$1,350–$1,500** estimate implies **+$366.97 to +$516.97** against $983.03 for the attachment’s own design. The revised topology has no priced delta yet. The unresolved protection, magnetics, capacitor and isolation choices change both quantities and candidate parts.

			***Update the redesign to address the open and partial findings, then give me the revised BOM with candidate part numbers, quantities, realistic volume prices, what was added or 				removed, and the cost delta from $983.03.***

Rev B is estimated at **$6,971.42 per system**, excluding cells, for a 100-system build. That is **$5,988.39 above the original $983.03**. The planning range is **$5,212.29–$10,076.84**. The workbook separates public quantity-tier prices from supplier-quote and custom-part allowances.

| Scope | Original | Rev B base | Delta |
|---|---:|---:|---:|
| Main inverter | $477.35 | $4,961.82 | +$4,484.47 |
| Four battery modules | $193.68 | $736.36 | +$542.68 |
| Pack and display | $312.00 | $1,273.24 | +$961.24 |
| **Total** | **$983.03** | **$6,971.42** | **+$5,988.39** |

The **119-line BOM** lists candidate part numbers, quantities, unit prices, sources and extended costs. It also reconciles the original 99 lines and marks removals, replacements and additions.



- **Added** reinforced PV isolation, a physical reverse-PV barrier, independent rail and DAB branch clamps, monitored source interruption, and switched sense inputs on both battery-monitor channels.
- **Changed** the BMS so a routine charge-only inhibit can preserve discharge. Severe faults still disconnect the pack.
- **Removed** the shared neutral and dedicated PWM branch stages, local balancing and reversal-indicator circuits, module SOC gauges, and internal module quick-disconnects.

The largest cost increases are source switchgear, residual-current and insulation monitoring, and battery fault protection. The DAB corner calculations and lumped rail load-rejection model were rerun. Detailed switching simulation, hardware fault tests, market approval and supplier quotes remain release gates.
