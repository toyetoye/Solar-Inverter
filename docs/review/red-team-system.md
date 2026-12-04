# Red-team review 1: system level

Independent review by a fresh AI reviewer that was given only the review pack, on 2026-12-04. Reproduced as received; file paths in it refer to the reviewer's own scratch files, which are not kept. The designer's verdict on each finding is in `findings.md`.

Read-only audit; nothing in `/home/user/solar-inverter` was changed. I ran my own copies of the battery-stage model in ngspice (scripts in `/tmp/claude-0/-home-user/5cc38eef-59dc-55e4-9834-dfb60b042b52/scratchpad/sim/`: `calc.py`, `runv.py`, `bias.py`, `chg.py`). The baseline reproduces the pack's 80 V / 380 V row (61.1 A RMS, 181 W). Standards clauses are from memory unless a source is cited; confidence is marked per finding.

## Findings, most serious first

**1. Shared 50 Hz neutral leg with non-isolated solar puts a full-rail step on the array every zero crossing**
- Severity: critical (will not pass, nuisance-trips, shock path)
- Where: output stage, neutral leg, solar inputs, earth-leakage sensor
- What is wrong:
  - Each output is a full bridge sharing a line-frequency leg. Neutral is tied to rail− for one half-cycle and rail+ for the other.
  - Neutral is earthed (grid, or the bond needed in island mode), so rail− and the whole array jump 380 to 500 V relative to earth 100 times a second.
  - Array capacitance is about 60 to 110 nF/kWp wet (SMA note), up to 200 nF/kWp (TI). For 14.4 kWp that is roughly 0.7 to 1.4 µF.
  - Charge per edge = C × V = 1.4 µF × 380 V = 0.53 mC, so mean leakage is 2 × 0.53 mC × 50 = 53 mA (66 mA at 470 V). The 50 Hz fundamental alone is 75 to 93 mA RMS. With a 200 µs edge the RMS is about 0.4 A.
  - IEC 62109-2 residual-current limits are 300 mA continuous and 30 mA sudden change in 0.3 s. A 30 mA RCD upstream will not hold. Touch current is far above 3.5 mA.
- Suggested fix: the cheapest that keeps the shared leg is bipolar switching with the neutral leg at full frequency and matched inductors in line and neutral, so the array sits at a steady half-rail. Cost is roughly one 52 A neutral inductor (about $20), fast devices in the neutral leg and about 1% efficiency. HERIC or H6 per output costs more.
- Confidence: high on mechanism, medium on magnitude.

**2. A shorted output transistor puts 380 to 500 V pulsed DC on a load circuit, and the fuse does not clear it**
- Severity: critical
- Where: output legs, load shedding, output fuses, "hardware over-current trip"
- What is wrong:
  - Upper IGBT of a leg shorted while the neutral leg keeps running for the other outputs: the load sees 0 / +rail at 50 Hz. Mean is 190 to 250 V DC; RMS is rail/√2 = 269 to 354 V.
  - A resistive load draws 1.17 to 1.54 times its normal current, which a 12/16/32 A fuse carries indefinitely. Appliance power supplies charge their 400 to 450 V capacitors to 500 V. Motors and transformers saturate.
  - The fuse has to break up to 500 V DC; an ordinary 250 V AC ceramic fuse cannot.
  - Shoot-through inside a leg dumps the rail (4,480 µF at 470 V = 495 J) and never passes the output Hall sensor. The $0.60 bootstrap drivers have no desaturation detection.
  - A healthy shed leg is not the hazard: the leg diodes reset the output to about 0 V each half-cycle and only leakage (about 1 mA hot) is available. It is still not isolation, and software can re-energise it at any moment.
- Suggested fix:
  - A hardware comparator per output for DC component and overvoltage, which kills all gate drives and drops the grid relays.
  - A rail-return shunt trip or desaturation detection per leg.
  - One relay per output (16 A and 32 A types, about $5 total) opened on shed.
  - 500 V DC-rated 10×38 fuses (about $4 each with holder).
- Confidence: high.

**3. The battery bridge sits directly across a 280 Ah pack with one 200 A fuse for everything**
- Severity: critical
- Where: battery stage, main fuse, breaker, "the battery stage is the disconnect"
- What is wrong:
  - Prospective short-circuit current: 105 to 117 V over 8 mΩ (32 × 0.25 mΩ, the datasheet 1 kHz figure) to 21 mΩ (with links, cables and DC resistance) gives about 5 to 14.6 kA. That is not "tens of kA", but the fuse still needs at least 20 kA DC interrupt rating at 150 V DC or more.
  - A shorted FET pair or shoot-through in any of 6 legs is fed first by 5,640 µF, then by the pack through a fuse sized for all three stages.
  - A resistive fault below about 250 A (a FET failed at 0.5 Ω dissipates about 20 kW) never blows the fuse.
  - The transformer does stop DC power flow when both bridges are off. It does nothing for faults on the battery side: FETs, the 12 electrolytics, bars, the battery-fed 40 W supply.
  - The breaker has no remote trip, so neither the BMS nor the safety loop can isolate the pack.
- Suggested fix:
  - An 80 to 100 A fast DC fuse per stage (3 × about $5).
  - A shunt-trip coil on the breaker driven by the safety loop (about $10); this is cheaper than a contactor.
  - A hardware short-circuit trip on the battery bus, and a fused feed for the auxiliary supply.
- Confidence: high on the hazard, medium on the current range.

**4. Grid disconnection is not single-fault tolerant, and island earthing is undefined**
- Severity: critical for grid connection
- Where: grid relays, neutral, earth-leakage sensor
- What is wrong:
  - A non-isolated inverter needs two series contacts in every live conductor, line and neutral, each with basic insulation, plus a welded-contact check before every connection. That is 4 contacts; the design has 2. (IEC 62109-2 4.4.4.15, VDE 0126-1-1, EN 50549-1 single-fault rule: memory, medium confidence.)
  - If the two relays are one in line and one in neutral, a single welded line contact plus the island neutral-earth bond back-feeds the grid through earth.
  - There is no neutral-earth bond relay for island mode. Without it the load RCDs do not work and neutral floats on a switching leg.
  - The residual-current sensor is on the grid port only. In island mode the fault current returns through the bond and the sensor never sees it.
  - The HF167F class has a 3.0 mm gap and carries 100 A, but its approved breaking current is 30 A, so it cannot break a fault.
- Suggested fix: 4 relays (about $26), a monitored bond relay (about $1.50), a grid-side fuse with 6 kA or more breaking capacity, and the residual-current sensor around all AC conductors on the inverter side of the bond.
- Confidence: medium-high.

**5. No pre-charge, and no fast overvoltage trip on the battery bus**
- Severity: critical for the bus on a charge-side disconnect; major for inrush
- Where: battery input, 12 × 470 µF 160 V, breaker and plugs
- What is wrong:
  - Closing 117 V onto 5,640 µF through 12 to 30 mΩ and 2 to 4 µH gives a 2.3 to 4.1 kA peak and a ring to 131 to 158 V on 160 V capacitors. Stored energy is 38.6 J; I²t is 1,300 to 3,200 A²s on every connection. Contacts will pit.
  - If the breaker opens or a plug is pulled while charging at 133 A, the bus rises at I/C = 133 / 5.64 mF = 23.6 V/ms. It passes 160 V in 1.8 ms and 200 V (the FET rating) in 3.5 ms.
- Suggested fix:
  - A 47 Ω resistor with a push-button or small relay across one breaker pole, and an interlock so the stages start only when the bus is within 5 V of the pack (about $2).
  - A hardware comparator trip at about 125 V acting in under 100 µs.
  - Route the safety loop through a first-break pilot contact in the power plug.
- Confidence: high.

**6. Battery-side capacitors carry about 4 times their ripple rating**
- Severity: major (early failure)
- Where: "Bulk capacitor, battery side"; simulation `Cin` / `Resr`
- What is wrong:
  - The pack shows 23.8 A RMS per stage, but the model has no cable inductance, so the battery wrongly shares the 100 kHz ripple.
  - With 2.5 µH of cable and 20 mΩ bank resistance my run gives 31.7 A RMS per stage, or 7.9 A per capacitor at 80 V (5.2 A at 100 V, 4.1 A at 117 V).
  - Distributor listings for 470 µF 160 V parts show 1.3 to 2.2 A at 50 to 100 kHz. Bank loss is about 20 W per stage, not the roughly 3 W implied by the model's 5 mΩ.
- Suggested fix: carry the ripple in film capacitors (about 60 to 100 µF per stage, about $10 to $15). Interleave the three stages 120° on one low-inductance bus and recompute for one-stage and two-stage running.
- Confidence: high on direction, medium on the ratings.

**7. Nothing controls transformer DC bias on the battery side**
- Severity: major
- Where: transformer, "Series film capacitor set", "Stage current transformer"
- What is wrong:
  - There is one series capacitor set per stage, and a current transformer cannot see DC.
  - With a 20 ns gate skew on the battery bridge (100 V / 420 V case), mean magnetising current reached 3.1 A after 30 ms and was still rising. The normal peak is 1.25 A.
  - Driver pulse-width distortion plus FET spread exceeds 20 ns. An ungapped core saturates.
- Suggested fix: a blocking capacitor on both windings, or (cheaper) peak-current sensing each half-cycle with a duty trim, plus a small core gap.
- Confidence: high.

**8. The battery stage has almost no power margin at 80 V**
- Severity: major
- Where: 3.5 µH series inductance, turns ratio 4.2, 80 V / 380 V
- What is wrong:
  - Ideal maximum = V1 × (V2/n) / (8 × f × L) = 80 × 90.5 / (8 × 50 kHz × 3.5 µH) = 5,170 W.
  - The model at 90° gives 4,897 W to the rail, with 99 A RMS.
  - Inductance +10%: 4 kW needs 58.9°. +20%: 71.5°, 69 A RMS, maximum 4,119 W. +25%: 3,961 W, so 4 kW cannot be reached.
  - Leakage-inductance tolerance is typically ±20%. With one shared phase command, the three stages share in proportion to 1/L.
- Suggested fix: target 2.8 to 3.0 µH, or hold the rail at 420 V or more below 90 V (maximum 5,714 W). Give each stage its own current loop.
- Confidence: high.

**9. A 380 V rail minimum is too low for grid operation**
- Severity: major
- Where: rail rule, 6 kW leg as charger
- What is wrong:
  - Ripple at 12 kW and 380 V = P / (2πf × C × V) = 12,000 / (314 × 4.48 mF × 380) = 22.4 V peak-to-peak, so the trough is 369 V.
  - A 253 V grid peaks at 358 V and needs about 377 V at 0.95 modulation.
  - G99 requires staying connected at 262.2 V for 1 s (peak 371 V) and 273.7 V for 0.5 s (peak 387 V). Below the grid peak the leg diodes rectify uncontrolled.
  - A 6 kW load step moves the rail at 3.3 V/ms.
- Suggested fix: rail trough at least 400 V whenever the relays are closed (set-point about 415 V), with load feed-forward. This removes rail-following below about 98 V battery.
- Confidence: high on arithmetic, medium-high on G99 numbers.

**10. 500 V capacitors and 650 V switches have no margin at 500 V open-circuit**
- Severity: major
- Where: rail capacitors, solar inputs, all 650 V devices
- What is wrong:
  - A boost stage cannot regulate when the string is above the rail; the diodes conduct and the string voltage becomes the rail voltage.
  - With no load the rail sits at open-circuit voltage: 500 V on 500 V capacitors. Installers' cold-weather errors go above that.
  - At 470 V the ripple peak is 479 V.
  - Hard-switched 650 V parts at 500 V plus 50 V overshoot run at 85%, above the usual 80% derating.
  - Two strings both above the rail cannot be tracked independently.
- Suggested fix: specify 450 V maximum open-circuit, with a hardware trip at 490 V.
- Confidence: high.

**11. The 100 Hz ripple must stay in the rail capacitors, and they are at their rating**
- Severity: major
- Where: rail buffer, rail control loop
- What is wrong:
  - If the rail loop passes 100 Hz, battery current is 0 to 300 A (184 A RMS at 80 V), which is above the 1C cell limit and the fuse. Each stage would need 8 kW peak.
  - The loop therefore needs a notch or bandwidth under about 15 Hz.
  - The capacitors then carry P/(V√2) = 22.3 A RMS at 380 V, or 2.8 A each (2.3 A at 470 V), plus switching ripple. Listed ratings for 560 µF 500 V parts are 2.2 to 2.5 A at 105 °C.
  - 4,500 µF is enough for ripple voltage (18 to 22 V) but not for ripple current with margin.
- Suggested fix: 10 capacitors, or 680 µF 450 V parts once finding 10 is fixed. State a battery 100 Hz ripple limit, for example under 10%.
- Confidence: medium-high.

**12. A single power-device failure can destroy the controller that runs the protections**
- Severity: major
- Where: hot-side microcontroller, non-isolated bootstrap drivers
- What is wrong: a gate-to-collector short puts rail voltage into the driver and the 3.3 V supply. That microcontroller also runs the neutral leg, the relays and grid protection.
- Suggested fix: relay coils fed through a charge pump that needs a toggling "alive" signal; gate-drive supply cut by the hardware latch; series resistors and clamps on every PWM line.
- Confidence: medium-high.

**13. Open-loop Hall sensors cannot meet the DC injection limit**
- Severity: major (certification)
- Where: 50 A and 100 A Hall sensors
- What is wrong: the G99 limit is 0.25% of rated current, which is 65 mA at 26 A. Open-loop Hall offset is about ±1% of full scale (0.5 to 1 A) and drifts.
- Suggested fix: a shunt with an isolated modulator on the grid leg (about $2.50), or a DC-offset integrator on the output voltage.
- Confidence: medium-high.

**14. The pack can be drained past cut-off, and the BMS stop path is not shown to be single-fault safe**
- Severity: major
- Where: battery-fed 40 W supply, safety loop, IEC 62619
- What is wrong:
  - After a low-voltage stop the auxiliary supply, the module boards and capacitor leakage keep drawing. At 5 W, a 400 Wh remainder lasts about 3 days before cells fall below 2.0 V.
  - Stopping charge relies on both bridges being off. The loop must remove gate-drive power by two independent hardware paths.
- Suggested fix: the breaker shunt trip from finding 3, a micro-amp sleep mode, and documented fail-safe gate-supply removal.
- Confidence: medium-high.

**15. Island-mode fault clearing and motor starting are undefined**
- Severity: major
- Where: output legs, inductors
- What is wrong:
  - A B16 breaker needs 80 A to trip magnetically. The 3.5 kW leg (40 A IGBT, 16 A inductor) cannot supply that, so 0.4 s disconnection is not achieved.
  - Air-conditioner starting current is 3 to 6 times 26 A, against a 28 A inductor and a 50 A sensor.
- Suggested fix: state short-circuit current and time, shut down within 0.4 s on undervoltage, require 30 mA RCDs on outputs, and size inductors for 60 A or more unsaturated.
- Confidence: medium-high.

**16. Grid-code functions are absent**
- Severity: major (blocks connection)
- Where: design summary; nothing is stated
- What is missing:
  - Loss-of-mains protection (IEC 62116 test; 1 Hz/s rate of change of frequency for 0.5 s).
  - Voltage and frequency stages; reconnection delay and ramp.
  - Over-frequency power reduction; reactive power capability.
  - Harmonics (EN 61000-3-12) and flicker (EN 61000-3-11).
  - Export limiting, which needs a meter or current-transformer input that is not in the parts list.
  - Locked protection settings.
  - Synchronisation check before closing; all three outputs must slew to the grid first.
  - A 26 A single-phase unit is above G98 (16 A) and above the roughly 4.6 kVA single-phase unbalance limit in Germany.
- Confidence: medium (memory).

**17. The grid-side arithmetic is inconsistent, and there is no bypass**
- Severity: minor to major
- Where: grid input, 6 kW leg
- What is wrong:
  - 63 A × 230 V = 14.5 kW, but the leg passes 26 A. Outputs 1 and 2 (6 kW via the rail) and charging share that 6 kW.
  - Output 3 pass-through is limited by its 32 A fuse.
  - If the inverter faults, outputs 1 and 2 are dead with the grid present.
  - The line and neutral path must survive 6 kA until the upstream breaker clears.
- Suggested fix: state "grid 58 A maximum, charge plus outputs 1 and 2 at most 6 kW", and add an external manual bypass.
- Confidence: high.

**18. Specific standards gaps**
- Severity: major
- IEC 62109-1: single-fault tests fail on findings 2, 3 and 5. Capacitor discharge: bleeding 4,480 µF from 500 V to 60 V in 5 minutes needs 31.6 kΩ (7 W continuous), and the battery bus holds 38.6 J. The transformer, auxiliary supply and display link need reinforced insulation (about 10 mm creepage). Touch current as in finding 1.
- IEC 62109-2: insulation threshold 500 V / 30 mA = 16.7 kΩ; residual-current self-test; relay rules; stand-alone output waveform and DC limits.
- IEC 62477-1: no short-circuit rating declared on any port.
- IEC 62619 and 62933-5-2: BMS functional-safety analysis that includes the inverter's stop path; propagation test (frame plus clear polycarbonate cover is not a fire enclosure); no earth-fault monitoring on the floating battery; UN 38.3 for modules.
- EMC: no filter on solar or battery ports (CISPR 11 DC-port limits). The Wi-Fi display brings the Radio Equipment Directive, including EN 18031 cybersecurity.
- Confidence: medium (memory).

**19. The simulation does not support the conclusions drawn from it**
- Severity: major
- Where: section 3
- What is wrong:
  - The fixed rail source hides the 100 Hz ripple, the rail loop and three-stage sharing.
  - It has a linear 400 µH magnetising inductance with no saturation, and an ideal transformer that passes DC.
  - It has no inductance tolerance and no cable inductance. Capacitor resistance is 5 mΩ, where about 20 mΩ is realistic. The two parallel FETs are 10 mΩ where about 13 mΩ hot is realistic.
  - Soft switching is judged from one edge of one leg at 0.9 × V, with linear capacitance.
  - The common case of a low battery under a high solar rail is missing. My runs: 82 V / 500 V at 4 kW charge gives a 91 A peak. At 400 W it gives 30.7 A RMS, 44 W loss (10%), and the battery bridge hard-switches.
  - "4 kW across the range" holds only at exactly 3.5 µH. "Efficiency" is conduction loss only.
- Suggested fix: add inductance spread, a saturable core, cable inductance, real capacitor resistance, a rail capacitor with a 100 Hz load, and three stages.
- Confidence: high.

**20. Which controller generates the battery-stage gate signals?**
- Severity: question
- Where: control; "Digital isolator ×3"; reinforced-isolation drivers on the battery side
- What is unclear: the phase shift needs resolution of a few nanoseconds across the barrier (1° = 55 ns). Two unsynchronised controllers cannot do that, and three isolators are too few for 6 to 12 PWM lines. Also not stated: whether the battery negative is earthed, and whether the two relays are both in line or one in line and one in neutral.

**21. Parts list: main unit is nearer $850 than $477**
- Severity: major
- Lines off by about 2 times or more (the pack's figure, then mine):

| Line | Pack | My estimate | Reason |
|---|---|---|---|
| Transformer, each | $9 | $30 to $40 | Core alone is about $10; 61 A foil, reinforced insulation, hipot |
| Series inductor, each | $1.50 | $8 to $10 | 62 µH, 20.5 A peak, full AC flux needs a PQ50-size core |
| Series capacitors, per stage | $1.50 | about $8 | Both windings |
| Battery-side capacitors, per stage | $3.60 | about $15 | Film needed |
| Boost inductor, each | $5.50 | about $11 | 0.19 J |
| Output inductors, total | $20 | about $45 | 0.74 J for the 6 kW leg |
| Output fuses, each | $0.80 | about $4 | DC rated |
| Output filters, each | $2.50 | about $5 | |
| 63 A grid filter | $6 | about $13 | |
| Heatsink | $18 | about $35 | 0.7 to 1 kW of loss |
| Grid relays, total | $11 | $26 | 4 needed |

- Lines that hold only with Chinese-brand parts: all MOSFETs and IGBTs, the 500 V capacitors ($4.80; about $6.50 from tier-1 makers), the UCC21520-class driver ($1.10).
- Saving: the solar current Hall sensors can be shunts, because the controller is rail-referenced.
- Missing lines: per-stage fuses $15; breaker shunt trip $10; pre-charge $2; output and bond relays $6; desaturation-capable drivers and supplies $12; neutral inductor $20; solar DC switch and filters $20; proper solar surge parts $5; bleeders and sensing $9; passives about $30 rather than $18.
- Pack: jumpers about $15 each; fuse and holder about $45; no cabinet for 173 kg of cells (about $80).
- My totals: about $1,450 to $1,500 of parts against $983. Add $120 to $200 for assembly and test. Certification is $150k to $300k one-off.
- `bom/make_bom.py` notes say "Rail: 400 to 450 V", contradicting 380 to 470 V.
- Confidence: medium (prices are my estimates).

**22. Smaller items**
- Severity: minor
- Copper bars are rated 160 A against 12 kW / (0.92 × 80 V) = 163 A. The 200 A fuse runs at 80%.
- Cells run at 0.56 to 0.58C at 80 V. That is within the 1C rating but above the 0.5C at which cycle life is specified.
- The 20 A boost diode carries 18 A average; use 30 A.
- Neutral-leg IGBTs must have co-packaged diodes.
- Bootstrap drivers must hold through 100% duty near zero crossings.
- No surge bypass diodes around the 6 kW leg.
- The pack reaches 116.8 V, 3 V under the 120 V class boundary.
- Confidence: high.

**23. Not mentioned at all**
- Fan-fail and over-temperature derating numbers.
- Controller cross-monitoring and watchdogs; firmware update safety.
- Cold-charge inhibit at system level.
- Solar reverse-polarity behaviour; DC arc detection.
- Enclosure IP rating; protective-earth sizing.
- Production hipot, calibration and burn-in.

## Tests to insist on

**Before a battery**
1. On a current-limited supply, prove every hardware trip with the controllers held in reset: overcurrent, shoot-through, bus overvoltage, safety loop.
2. Measure pre-charge and hot-unplug bus waveforms; the bus must stay under 130 V.
3. Short one battery-side FET on a fused capacitor bank and confirm the stage fuse clears without fire.
4. Measure battery-side capacitor ripple and case temperature at 80 V and 4 kW.
5. Measure magnetising current and saturation with deliberate 50 ns skew.
6. Measure the 4 kW limit with series inductance +20%.
7. Measure standby drain after a BMS stop.

**Before a solar string**
1. Insulation test trips at 16.7 kΩ on either pole.
2. Leakage current with 1.5 µF from each pole to earth, neutral earthed; residual-current trips at 30, 60, 150 and 300 mA including DC.
3. A 500 V source held on an unloaded rail; rail overvoltage trip.

**Before the grid**
1. Each relay welded in turn is detected and connection refused.
2. Loss-of-mains test with matched load; voltage and frequency trip times.
3. DC injection under 65 mA, hot and cold.
4. 273.7 V for 0.5 s with no uncontrolled current.
5. Each output IGBT shorted in turn: the output is dead within 20 ms and never exceeds 253 V.
6. Output short circuit and motor start; heat run at 12 kW.

Sources used for the checked component and array figures:
- [SMA technical information on leakage currents](https://files.sma.de/downloads/Ableitstrom-TI-en-26.pdf)
- [TI reference design TIDUF64](https://ti.com/document-viewer/lit/html/TIDUF64/GUID-1E0C743F-D870-4787-887A-83EFD25D0AA3)
- [Hongfa HF167F datasheet](https://static6.arrow.com/aropdfconversion/d09cdf07f538b0c05f7d7285e96996b4081503e3/hf167f.pdf)
- [Rubycon 560 µF 500 V listing](https://www.digikey.ca/en/products/detail/rubycon/500VXT560MEFCSN35X45/25269569)
- [Nichicon 560 µF 500 V listing](https://www.digikey.ca/en/products/detail/nichicon/LGC2H561MELB60/18742682)
- [Chemi-Con 470 µF 160 V listing](https://www.digikey.de/en/products/detail/chemi-con/EKMQ161ELL471MM40S/3983023)
- [Nichicon 470 µF 160 V listing](https://www.digikey.de/en/products/detail/nichicon/LGU2C471MELY/1004286)
