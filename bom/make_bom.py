from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill
from openpyxl.worksheet.table import Table, TableStyleInfo

# Revision D: the transformers and inductors follow the designs in hardware/magnetics/. Prices are still estimates.
HEAD = ["Section", "Item", "Quantity", "Unit cost (USD)", "Line total (USD)", "Specification or candidate part", "Notes"]

main = [
 ("Battery stage", "MOSFET, battery side", 24, 2.40, "200 V, 12 mΩ or lower, TO-247 (IRFP4668 class)", "Three 4.3 kW stages; two in parallel per position. Move to 250 V parts if the measured turn-off spike passes 160 V"),
 ("Battery stage", "Half-bridge gate driver, battery side", 6, 0.85, "Bootstrap type, 4 A (IRS21867S)", "Two per stage board. The battery-side controller sits on this side and times both bridges"),
 ("Battery stage", "MOSFET, rail side", 12, 3.20, "650 V, 80 mΩ or lower, fast body diode, TO-247", "Needed for two-way operation (charging)"),
 ("Battery stage", "Isolated dual gate driver, rail side", 6, 2.20, "Reinforced isolation (UCC21520DW); 15 V from the control board, bootstrap for the upper switches", "Two per stage board. Carries the timing across the isolation barrier"),
 ("Battery stage", "Power transformer, 4.3 kW", 3, 30.00, "Ferrite E 65/32/27 core (N87) with a 0.05 mm spacer; 5 turns of copper foil 38 × 0.25 mm; 21 turns of triple-insulated litz wire, 420 strands of 0.1 mm", "Custom part; build sheet in hardware/magnetics/. The litz wire's insulation is the barrier between the battery and the mains side"),
 ("Battery stage", "Series inductor", 3, 16.00, "52 µH on the rail side: ferrite E 65/32/27 core (N87) with a 2.5 mm centre gap, 12 turns of the transformer's litz wire. 15 A RMS, holds its value to 30 A", "Custom part; build sheet in hardware/magnetics/. With the transformer's leakage the stage has 53 µH, within 20% of target"),
 ("Battery stage", "Blocking capacitor set", 3, 9.00, "Battery winding 4 × 10 µF 250 V; rail winding 2 × 2.2 µF 630 V; polypropylene", "Keeps DC out of the transformer. Four 10 µF parts share the current better than two 20 µF and fit the board"),
 ("Battery stage", "Film capacitor, battery side", 6, 4.20, "40 µF 250 V polypropylene, 15 A RMS or more", "Two per stage, next to the bridge; carries most of the ripple"),
 ("Battery stage", "Bulk capacitor, battery side", 12, 1.30, "470 µF 160 V, low ESR, 105 °C", "Four per stage"),
 ("Battery stage", "Stage current sensor", 3, 2.20, "Hall type that reads DC, 100 A (Allegro ACS758LCB-100B)", "Sees a slow drift toward saturation, which a current transformer cannot"),
 ("Battery stage", "Stage fuse with holder", 3, 4.50, "80 A fast, 150 V DC or more", "Limits the damage if one stage fails short"),
 ("Battery stage", "Copper bars for battery path", 1, 10.00, "Tin-plated copper, 200 A", "Custom part"),
 ("Battery stage", "Battery input terminal", 2, 1.50, "M8 brass stud", ""),
 ("Battery disconnect", "Battery contactor", 1, 32.00, "200 A continuous, DC rated, opens when its coil loses power (Hongfa HFE82V-200 class)", "Opened by either permit loop, the hardware trips, or loss of the controller's alive signal"),
 ("Battery disconnect", "Pre-charge relay and resistor", 1, 8.00, "47 Ω 50 W pulse-rated resistor, 10 A DC relay", "Charges the input capacitors gently before the contactor closes"),
 ("Battery disconnect", "Reverse-polarity lockout", 1, 1.50, "Diode and comparator ahead of the contactor coil", "The contactor cannot close onto a reversed battery"),
 ("Battery disconnect", "Battery over-voltage and over-current trip", 1, 2.50, "Comparators and latch: 130 V, and 250 A on the pack shunt", "Works without software. Raised from 125 V after the system simulation"),
 ("Battery disconnect", "Contactor coil driver", 1, 2.00, "Powered only while the alive signal toggles; economiser", ""),
 ("Rail", "Buffer capacitor", 16, 3.10, "1,200 µF 315 V electrolytic, snap-in, 105 °C", "Two in series, eight pairs: 4,800 µF at 630 V"),
 ("Rail", "Balancing and discharge set", 1, 9.50, "Balancing resistors and an 800 V switch on the rail board; 1 kΩ 100 W aluminium-clad resistor bolted to the case", "Keeps the series pairs equal; empties the rail in about 15 s after shutdown"),
 ("Rail", "Film capacitor", 9, 1.80, "10 µF 630 V polypropylene", "One on each stage board, four on the bridge board, two on the rail board"),
 ("Solar inputs", "DC isolator switch", 1, 16.00, "4-pole rotary, 600 V DC or more, 25 A, lockable", "Both strings; lets the unit be made safe in daylight"),
 ("Solar inputs", "Boost inductor", 2, 24.00, "0.8 mH, 18 A: amorphous cut core AMCC-63 with two coil formers, 60 turns of litz wire, 100 strands of 0.3 mm. 0.95 T at 28 A", "Custom part, one per string; build sheet in hardware/magnetics/. Priced for a core from a Chinese maker"),
 ("Solar inputs", "Boost switch", 2, 2.80, "650 V 50 A IGBT, TO-247", ""),
 ("Solar inputs", "Boost diode", 2, 3.20, "650 V 30 A silicon-carbide Schottky, two halves in one TO-247 (C3D30065D class)", ""),
 ("Solar inputs", "Bypass diode", 2, 0.80, "600 V 30 A, two halves in one TO-247 (MUR3060WT class)", "Carries current when panel voltage is above the rail"),
 ("Solar inputs", "Low-side gate driver, dual", 2, 0.50, "5 A (UCC27524D)", "One for the two boost switches, one for the rail bleed switch"),
 ("Solar inputs", "Input film capacitor", 4, 1.80, "10 µF 630 V", ""),
 ("Solar inputs", "Current shunt and amplifier", 2, 1.10, "2 mΩ 3 W shunt in the negative lead, amplifier with a gain of 50 (INA181A2)", "Replaces the Hall sensor: cheaper, and the boost stage shares its negative with the controller"),
 ("Solar inputs", "Surge protection set", 2, 2.50, "20 mm varistor, 550 V DC class, on the rail board; gas tube to earth wired off the board", "External surge arresters at the array are still needed; lightning is common"),
 ("Solar inputs", "Panel connector pair", 2, 2.50, "MC4-compatible, panel mount", ""),
 ("Solar inputs", "Insulation test circuit", 1, 4.50, "800 V transistor and six 1 MΩ 3.5 kV resistors (Vishay VR37 class), on the AC board", "Checks panel insulation to earth before start"),
 ("Output stage", "IGBT, bridge and freewheel", 10, 3.60, "650 V 75 A with fast diode, TO-247", "One 12 kVA bridge: two in parallel in each of four positions, plus two freewheel switches"),
 ("Output stage", "Isolated dual gate driver", 3, 2.20, "Reinforced isolation (UCC21520DW)", ""),
 ("Output stage", "Isolated gate-drive supply", 4, 7.50, "15 V in, +15 V and −5 V out, 2 W (Murata MGJ2D151505SC)", "One each for the two upper positions and the freewheel pair, one shared by the lower positions. A bought part instead of a designed supply"),
 ("Output stage", "Filter inductor", 2, 38.00, "0.35 mH, 55 A RMS, holds its value to 90 A: amorphous cut core AMCC-125 with two coil formers, 44 turns of flat copper wire 5.6 × 4.0 mm (1.4 kg)", "Custom part, one in the live line and one in the neutral line; build sheet in hardware/magnetics/. Priced for a core from a Chinese maker"),
 ("Output stage", "Filter capacitor", 2, 2.20, "4.7 µF 310 V AC film, X2, humidity-rated grade (9.4 µF together)", "Ordinary film capacitors lose capacitance in damp heat"),
 ("Output stage", "Filter damping branch", 1, 4.60, "4 × 4.7 µF 310 V AC film (humidity-rated) in series with a 3.3 Ω 25 W resistor bolted to the case", "Stops the filter ringing against electronic loads; about 7 W of loss"),
 ("Output stage", "Varistor across the filter capacitor", 1, 0.60, "20 mm, 300 V AC class", "Absorbs the spike when a house breaker opens under load"),
 ("Output stage", "Shunt and isolated amplifier", 1, 5.50, "Two 2 mΩ 3 W shunts in parallel; isolated amplifier that makes its own supply (AMC3301)", "Measures DC in the output, which Hall sensors cannot do accurately"),
 ("Output stage", "Bridge current sensor", 1, 2.80, "Hall type, 100 A (ACS758LCB-100B)", "Fast over-current trip"),
 ("Output stage", "Output relay", 3, 3.20, "33 A, 12 V coil, contact gap 1.5 mm or more (Panasonic ALFG2PF12); the same part on all three", "Load shedding: each output is switched off by its relay. The largest output sits behind a 32 A fuse"),
 ("Output stage", "Output current sensor", 3, 2.40, "Hall type, 50 A (ACS758LCB-050B)", "Per-output metering and overload shedding"),
 ("Output stage", "Output fuse with holder", 3, 2.50, "16 A, 20 A and 32 A ceramic, 10 × 38 mm", ""),
 ("Output stage", "Output terminal block set", 1, 4.50, "Three live, neutral, earth", ""),
 ("Grid input", "Grid relay", 4, 6.80, "90 A, normally open, solar-inverter grade (Hongfa HF167F class)", "Two in the live line and two in the neutral line. Mounted off the boards, with the grid fuse and start-up limiter"),
 ("Grid input", "Neutral-to-earth relay", 1, 4.50, "30 A with a monitoring contact", "Bonds neutral to earth only while running off-grid"),
 ("Grid input", "Relay coil driver and weld check", 1, 2.50, "Coil economiser; voltage sensing on both sides of each relay pair", "Coil hold voltage for the chosen relay still to be confirmed"),
 ("Grid input", "Grid fuse with holder", 1, 5.50, "63 A, 500 V AC", ""),
 ("Grid input", "Current sensor", 1, 2.80, "Hall type, 100 A (ACS758LCB-100B)", "On the AC board"),
 ("Grid input", "Surge protection set", 1, 2.50, "Two 20 mm varistors with thermal cut-out plus gas tube", "Sized for a wide-swinging supply; an external arrester is still needed"),
 ("Grid input", "Interference filter, 63 A", 1, 14.00, "Common-mode choke plus capacitors, no more than 14 nF to earth", "Custom part; one filter on the shared AC bus"),
 ("Grid input", "Inrush limiter with bypass relay", 1, 3.00, "", "For starting from the grid with a flat battery"),
 ("Grid input", "Earth-leakage sensor", 1, 12.00, "Senses AC and DC leakage; all AC conductors pass through it", "A certified part costs about $22; fit it before any product sale"),
 ("Grid input", "Grid terminal block", 1, 3.00, "16 to 25 mm²", ""),
 ("Control and sensing", "Main control microcontroller", 1, 5.80, "STM32G474RET6", "Runs solar, rail and the output bridge"),
 ("Control and sensing", "Battery-side microcontroller", 1, 5.80, "STM32G474RET6", "Times all six bridges of the battery stages; runs the contactor and the module bus. The 64-pin part: the 48-pin one has too few pins"),
 ("Control and sensing", "Digital isolator", 2, 1.60, "Reinforced isolation, output low when one side is unpowered (ISO7721FDWV)", "Serial link and 'not tripped' lines between the battery side and the rail side"),
 ("Control and sensing", "CAN transceiver, module bus", 1, 0.90, "With surge protection", ""),
 ("Control and sensing", "Isolated CAN transceiver, display link", 1, 2.50, "Reinforced isolation (ISO1042DWV)", "The display is touched by the user"),
 ("Control and sensing", "Battery current shunt and amplifier", 1, 6.00, "100 µΩ, 300 A; amplifier with a gain of 50 (INA181A2)", "Amplifier offset limits accuracy to about ±1.5 A. Charge counting, protection and the permit-loop direction check"),
 ("Control and sensing", "Voltage sensing networks", 1, 5.50, "High-voltage resistor strings plus amplifiers", "Rail and its midpoint, two solar inputs, AC bus, grid, both sides of the relays"),
 ("Control and sensing", "Temperature sensor", 10, 0.20, "10 kΩ NTC", "Heatsink, transformers, inductors, inlet air"),
 ("Control and sensing", "Hardware trip, permit-loop and alive circuits", 1, 4.50, "Comparators, latch, loop current sources and window comparators", "Removes gate-drive power and opens the contactor without software"),
 ("Control and sensing", "Small passives and protection parts", 1, 22.00, "Resistors, capacitors, diodes, gate clamps", "Lot"),
 ("Internal power supplies", "Battery-side supply module", 1, 14.00, "Bought module: 80 to 117 V DC in (72 to 144 V type), 12 V out, about 40 W; fed through a 2 A fuse", "Feeds the battery-side controller, fans and contactor coil"),
 ("Internal power supplies", "Isolated supply module, battery to rail side", 1, 10.00, "Bought module: same input, 15 V out, about 15 W, reinforced insulation", "Feeds the rail-side controller and gate drives from the battery"),
 ("Internal power supplies", "Start-up supply module from the rail or grid", 1, 12.00, "Bought module: 15 V out, about 15 W, input up to 520 V DC", "Lets the unit start from solar or grid with the battery disconnected. Ordinary mains modules stop at about 370 V DC: choose one made for three-phase or solar use"),
 ("Internal power supplies", "Local regulators", 1, 3.00, "Three step-down regulators (TPS54202) and two 3.3 V regulators, on the control board", "Set. The display link takes its 5 V from the display"),
 ("Board, cooling, enclosure", "Battery stage board", 3, 9.00, "4-layer, 2 oz outer copper, 245 × 115 mm", "Custom part. Files in hardware/main-unit/stage/"),
 ("Board, cooling, enclosure", "Rail and solar board", 1, 16.00, "4-layer, 2 oz outer copper, 262 × 190 mm", "Custom part. Files in hardware/main-unit/rail/"),
 ("Board, cooling, enclosure", "Output bridge board", 1, 8.00, "4-layer, 2 oz outer copper, 200 × 125 mm", "Custom part. Files in hardware/main-unit/bridge/"),
 ("Board, cooling, enclosure", "AC board", 1, 13.00, "4-layer, 2 oz outer copper, 240 × 172 mm", "Custom part. Files in hardware/main-unit/ac/"),
 ("Board, cooling, enclosure", "Control board", 1, 9.00, "4-layer, 1 oz copper, 228 × 150 mm", "Custom part. Files in hardware/main-unit/control/"),
 ("Board, cooling, enclosure", "Ribbon cables, box headers and board-to-board leads", 1, 9.00, "Three 16-way, one 20-way, one 16-way and one 34-way ribbon, none longer than 200 mm; two-wire leads", "Set"),
 ("Board, cooling, enclosure", "Heatsink", 1, 42.00, "Aluminium extrusion sized for 1.3 kW with forced air", "Custom part"),
 ("Board, cooling, enclosure", "Fan", 2, 8.50, "120 × 38 mm, ball bearing, with speed signal", "A stopped fan is detected"),
 ("Board, cooling, enclosure", "Insulating pads, clips, screws", 1, 7.00, "", "Set"),
 ("Board, cooling, enclosure", "Enclosure", 1, 55.00, "Sheet steel, powder-coated, with washable dust filters", "Custom part"),
 ("Board, cooling, enclosure", "Internal wiring, glands, labels", 1, 12.00, "", "Lot"),
 ("Board, cooling, enclosure", "Protective board coating", 1, 3.00, "Conformal coating", "Dust and humidity"),
]

module = [
 ("Board", "Circuit board", 1, 3.50, "2-layer, 150 × 100 mm, 1.6 mm", "Layout and ordering files are in hardware/battery-module/. Mounts on the end plate, not along the cells"),
 ("Electronics", "Cell monitor chip", 1, 3.20, "TI BQ7695202, settings programmed before fitting", "Measures cells, drives balancing, opens the permit loops without the processor"),
 ("Electronics", "Module microcontroller", 1, 2.10, "STM32G0B1CBT6 (48-pin)", "The 32-pin part has no crystal pins"),
 ("Electronics", "Crystal with capacitors", 1, 0.30, "8 MHz", "CAN needs an accurate clock"),
 ("Electronics", "Isolated CAN transceiver", 1, 2.50, "TI ISO1042DWV, reinforced isolation", "Each module sits at a different voltage"),
 ("Electronics", "Solid-state relay", 2, 0.65, "Toshiba TLP241A, wide-lead version", "One in the charge-permit loop, one in the discharge-permit loop"),
 ("Electronics", "Logic gate and alive circuit", 2, 0.12, "74LVC1G08, with a diode pump shared between the two", "A loop closes only while the chip is healthy and the processor is running"),
 ("Electronics", "Wake circuit", 1, 0.30, "Optocoupler LTV-817M and a dual diode", "Wakes the chip from the button or from the data cable"),
 ("Electronics", "Balancing transistor set", 8, 0.18, "PNP PBSS5240T with base resistor and protection diode", "The chip's own switch is limited to 0.1 A, so it drives this transistor"),
 ("Electronics", "Balancing resistor", 16, 0.08, "16 Ω, 2 W; two in parallel per cell", "About 0.4 A per cell"),
 ("Electronics", "Sense filter set", 9, 0.08, "100 Ω and 220 nF", ""),
 ("Electronics", "Temperature sensor set", 3, 0.45, "10 kΩ NTC on a lead, with series resistor and 2.2 nF", "Pressed against the bars"),
 ("Electronics", "Status LED, gauge LEDs, button, programming header", 1, 0.45, "", "Set"),
 ("Electronics", "Harness header, 10-way keyed", 1, 0.60, "Locking, 3 mm pitch", "All cell leads arrive through one plug"),
 ("Electronics", "Data connector with surge protection", 2, 1.05, "8-way locking, keyed differently for in and out", ""),
 ("Electronics", "Supply transistor, diodes and small passives", 1, 1.60, "BCP56, BAS21, 220 Ω 1 W", "Set"),
 ("Power path", "Link bar", 7, 1.50, "Flexible tin-plated copper, 72 mm pitch, 2 mm thick, 6.5 mm holes", "Commodity part for these cells"),
 ("Power path", "Module terminal bar", 2, 2.00, "Tin-plated copper", "Custom part"),
 ("Power path", "Cell harness", 1, 6.00, "Ten leads cut to length, ring terminals, a 125 V DC fuse at each ring (1 A; 2 A on the negative lead), 10-way plug", "Checked with the test plug before it is fitted"),
 ("Power path", "Flange nut", 16, 0.08, "M6, serrated flange, no separate washer", "Welded M6 studs with 10.3 mm of thread; tighten to 5 N·m on dry threads (EVE maximum 6 N·m)"),
 ("Power path", "Keyed power connector", 2, 4.50, "200 A energy-storage type, orange and black", ""),
 ("Mechanical", "Clear cover with standoffs", 1, 4.00, "Vented polycarbonate, flame-retardant grade", ""),
 ("Mechanical", "Protective board coating", 1, 0.80, "Conformal coating, applied after the board passes its tests", "Boards in a switched-off system reach 96% humidity in the rainy season"),
]

other = [
 ("Battery pack", "Module frame set", 4, 18.00, "End plates, threaded rods, insulation sheets", "Applies the clamping force the cells need"),
 ("Battery pack", "Power jumper, module to module", 3, 9.00, "50 mm², keyed plugs both ends", ""),
 ("Battery pack", "Main battery cable", 2, 18.00, "50 mm², 1.5 m, keyed plug with a pilot contact at the inverter end", "Pulling the plug opens the contactor first"),
 ("Battery pack", "Data cable", 4, 2.20, "8-way locking, shielded", ""),
 ("Battery pack", "End plug", 1, 0.80, "Two 1 kΩ and one 120 Ω resistor in a data plug", "Closes both permit loops and terminates the bus at the last module"),
 ("Battery pack", "Harness test plug", 1, 4.00, "Mating 10-way socket with a light per cell and a polarity light", "One per installer; not yet designed"),
 ("Battery pack", "Main battery fuse with holder", 1, 32.00, "200 A, 150 V DC or more, able to interrupt 20 kA", ""),
 ("Battery pack", "Manual battery switch", 1, 45.00, "2-pole, 250 A, 150 V DC or more", "For isolation during work; the fuse and contactor clear faults"),
 ("Battery pack", "Contact paste, paint marker", 1, 4.00, "", "Lot. Paste on contact faces only. No thread-locking compound: it changes the clamp force at a given torque"),
 ("Display unit", "10.1-inch touch display board", 1, 85.00, "ESP32-P4 with Wi-Fi co-processor, all-in-one board", "Waveshare lists this class at about $80 to $90"),
 ("Display unit", "CAN transceiver and cable to main board", 1, 1.80, "", ""),
 ("Display unit", "Memory card and clock battery", 1, 4.00, "", "History logging; schedules without internet"),
 ("Display unit", "External Wi-Fi antenna", 1, 1.50, "", "If the chosen board supports one"),
 ("Display unit", "Bezel, mounting frame, 2 m cable", 1, 8.00, "", ""),
]

notes = [
 "What these numbers are",
 "All prices are estimates for quantities in the low hundreds, not supplier quotes. Every candidate part must be checked against its datasheet and current stock before ordering.",
 "Revision D. The transformers and inductors now follow the designs in hardware/magnetics/: the cores, wire and turns are named, and their prices are re-estimated from the materials. This adds about $83 to the main unit. Changes from revision C: transformer on a ferrite E 65/32/27 core; series inductor on the same core size instead of a small ring; boost and filter inductors on amorphous cut cores instead of powder rings.",
 "Revision C. The main unit follows the five boards in hardware/main-unit/. Board prices are estimates by area for quantities in the low hundreds: a handful of prototypes costs several times more per board, and the JLCPCB site gives the real figure.",
 "Changes from revision B: five boards instead of one; bought supply modules instead of designed ones; bought isolated gate supplies for the output bridge; shunts instead of Hall sensors for the solar currents; one size of output relay; the battery-side controller is the 64-pin part; no separate memory chip (the controllers' own memory is used).",
 "Battery cells (32 × EVE LF280K), assembly labour, testing, certification and shipping are not included.",
 "",
 "Design the list is based on",
 "Battery: 32 cells in series in four 8-cell modules, 80 to 117 V. A contactor with pre-charge disconnects it.",
 "Battery stage: three 4.3 kW two-way isolated stages.",
 "Rail: 420 to 470 V when working; capacitors rated 630 V, transistors 650 V.",
 "Solar: two tracked inputs, up to 9 panels and 500 V each, about 18 A each.",
 "Output: one 12 kVA bridge feeding a shared AC bus. Three outputs of 2.5, 3.5 and 6 kVA, each shed by its own relay.",
 "Grid: 63 A, through four relays (two per line) onto the shared AC bus. The bridge works backwards as the charger.",
 "",
 "Left out of this personal build, with space kept for them",
 "Metal battery enclosure (about $75), heat barriers between cells (about $10 a module), a second over-voltage protector on each module, arc detection on the solar inputs, and the certified earth-leakage sensor.",
 "",
 "Custom parts",
 "Items marked 'Custom part' have to be designed and made to order: the circuit boards, transformers, inductors, copper bars, heatsink and enclosure. The circuit boards have ordering files in the hardware folder, and the transformers and inductors have build sheets in hardware/magnetics/. The copper bars, heatsink and enclosure do not yet have drawings.",
]

wb = Workbook()
fill = PatternFill("solid", fgColor="F3F3F3")
money = '"$"#,##0.00'

def bom_sheet(ws, total_label, rows, tname):
    ws["A1"] = total_label
    ws["A1"].font = Font(bold=True)
    for c, h in enumerate(HEAD, 1):
        cell = ws.cell(row=3, column=c, value=h); cell.fill = fill; cell.font = Font(bold=True)
    for r, (sec, item, qty, cost, spec, note) in enumerate(rows, 4):
        ws.cell(row=r, column=1, value=sec); ws.cell(row=r, column=2, value=item)
        ws.cell(row=r, column=3, value=qty)
        ws.cell(row=r, column=4, value=cost).number_format = money
        ws.cell(row=r, column=5, value=f"=C{r}*D{r}").number_format = money
        ws.cell(row=r, column=6, value=spec or None).alignment = Alignment(wrap_text=True, vertical="top")
        ws.cell(row=r, column=7, value=note or None).alignment = Alignment(wrap_text=True, vertical="top")
    last = 3 + len(rows)
    ws["B1"] = f"=SUM(E4:E{last})"; ws["B1"].number_format = money; ws["B1"].font = Font(bold=True)
    t = Table(displayName=tname, ref=f"A3:G{last}")
    t.tableStyleInfo = TableStyleInfo(name="TableStyleLight1", showRowStripes=False)
    ws.add_table(t)
    for col, w in zip("ABCDEFG", (24, 38, 10, 15, 16, 46, 52)):
        ws.column_dimensions[col].width = w
    return last

# Summary first
ws0 = wb.active; ws0.title = "Summary"
ws1 = wb.create_sheet("Main unit"); bom_sheet(ws1, "Main unit total (USD)", main, "MainUnit")
ws2 = wb.create_sheet("Battery module"); bom_sheet(ws2, "One battery module total (USD)", module, "BatteryModule")
ws3 = wb.create_sheet("Pack and display"); last3 = bom_sheet(ws3, "Pack items and display total (USD)", other, "PackDisplay")
ws4 = wb.create_sheet("Notes")
for i, line in enumerate(notes, 1):
    c = ws4.cell(row=i, column=1, value=line or None)
    c.alignment = Alignment(wrap_text=True, vertical="top")
    if line in ("What these numbers are", "Design the list is based on", "Left out of this personal build, with space kept for them", "Custom parts"): c.font = Font(bold=True)
ws4.column_dimensions["A"].width = 110

ws0["A1"] = "Total parts cost, excluding battery cells (USD)"; ws0["A1"].font = Font(bold=True)
ws0["B1"] = "=SUM(D5:D8)"; ws0["B1"].number_format = money; ws0["B1"].font = Font(bold=True)
ws0["A2"] = "Battery cells needed (EVE LF280K, priced separately)"; ws0["B2"] = 32
for c, h in enumerate(["Section", "Quantity", "Cost each (USD)", "Total (USD)", "Notes"], 1):
    cell = ws0.cell(row=4, column=c, value=h); cell.fill = fill; cell.font = Font(bold=True)
pack_rows = [i for i, r in enumerate(other, 4) if r[0] == "Battery pack"]
disp_rows = [i for i, r in enumerate(other, 4) if r[0] == "Display unit"]
srows = [
 ("Main unit (inverter)", 1, "='Main unit'!B1", "Five boards, power parts, cooling and enclosure"),
 ("Battery module board assembly", 4, "='Battery module'!B1", "Board, bars, harness, connectors and cover for 8 cells"),
 ("Battery pack items", 1, f"=SUM('Pack and display'!E{pack_rows[0]}:E{pack_rows[-1]})", "Frames, cables, main fuse and battery switch"),
 ("Display unit", 1, f"=SUM('Pack and display'!E{disp_rows[0]}:E{disp_rows[-1]})", "10.1-inch touch screen with Wi-Fi"),
]
for r, (sec, qty, each, note) in enumerate(srows, 5):
    ws0.cell(row=r, column=1, value=sec); ws0.cell(row=r, column=2, value=qty)
    ws0.cell(row=r, column=3, value=each).number_format = money
    ws0.cell(row=r, column=4, value=f"=B{r}*C{r}").number_format = money
    ws0.cell(row=r, column=5, value=note)
t = Table(displayName="Summary", ref="A4:E8"); t.tableStyleInfo = TableStyleInfo(name="TableStyleLight1", showRowStripes=False)
ws0.add_table(t)
for col, w in zip("ABCDE", (50, 10, 16, 14, 46)): ws0.column_dimensions[col].width = w
import os; wb.save(os.path.join(os.path.dirname(os.path.abspath(__file__)), "parts-list.xlsx"))

# print expected totals
tm = sum(q*c for _,_,q,c,_,_ in main); tb = sum(q*c for _,_,q,c,_,_ in module)
tp = sum(q*c for s,_,q,c,_,_ in other if s=="Battery pack"); td = sum(q*c for s,_,q,c,_,_ in other if s=="Display unit")
print(f"main {tm:.2f}  module {tb:.2f} x4 = {4*tb:.2f}  pack {tp:.2f}  display {td:.2f}  total {tm+4*tb+tp+td:.2f}")
print(len(main), len(module), len(other))
