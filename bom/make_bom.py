from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill
from openpyxl.worksheet.table import Table, TableStyleInfo

HEAD = ["Section", "Item", "Quantity", "Unit cost (USD)", "Line total (USD)", "Specification or candidate part", "Notes"]

main = [
 ("Battery stage", "MOSFET, battery side", 24, 1.60, "200 V, 12 mΩ or lower, TO-247 (IRFP4668 class)", "Three 4 kW stages; two in parallel per switch position"),
 ("Battery stage", "Isolated dual gate driver, battery side", 6, 1.10, "4 A, reinforced isolation (UCC21520 class)", ""),
 ("Battery stage", "MOSFET, rail side", 12, 1.90, "650 V, 80 mΩ or lower, fast body diode, TO-247", "Needed for two-way operation (charging)"),
 ("Battery stage", "Half-bridge gate driver, rail side", 6, 0.60, "650 V bootstrap type, 2 A or more", ""),
 ("Battery stage", "Power transformer, 4 kW", 3, 9.00, "Ferrite, PQ65-class core, custom wound", "Custom part; chassis-mounted; provides battery isolation"),
 ("Battery stage", "Series inductor", 3, 1.50, "Custom, value from magnetics design", "May be built into the transformer"),
 ("Battery stage", "Series film capacitor set", 3, 1.50, "Polypropylene, value from magnetics design", ""),
 ("Battery stage", "Bulk capacitor, battery side", 12, 0.90, "470 µF 160 V, low ESR, 105 °C", ""),
 ("Battery stage", "Stage current transformer", 3, 0.60, "1:100 class", ""),
 ("Battery stage", "Copper bars for battery path", 1, 6.00, "Tin-plated copper, soldered to board, 160 A", "Custom part"),
 ("Battery stage", "Battery input terminal", 2, 1.50, "M8 brass stud", ""),
 ("Rail", "Buffer capacitor", 8, 4.80, "560 µF 500 V electrolytic, snap-in, 105 °C", "About 4,500 µF total for 12 kW single-phase ripple"),
 ("Rail", "Film capacitor", 4, 1.00, "4.7 µF 630 V polypropylene", ""),
 ("Rail", "Discharge resistor set", 1, 0.50, "", "Drains the rail after shutdown"),
 ("Solar inputs", "Boost inductor", 2, 5.50, "About 0.8 mH, 20 A, sendust toroid", "Custom part; one per string"),
 ("Solar inputs", "Boost switch", 2, 1.50, "650 V 50 A IGBT or MOSFET, TO-247", ""),
 ("Solar inputs", "Boost diode", 2, 1.40, "650 V 20 A silicon-carbide Schottky", ""),
 ("Solar inputs", "Bypass diode", 2, 0.50, "600 V 30 A", "Carries current when panel voltage is above the rail"),
 ("Solar inputs", "Low-side gate driver, dual", 1, 0.35, "4 A", ""),
 ("Solar inputs", "Input film capacitor", 4, 1.20, "10 µF 630 V", ""),
 ("Solar inputs", "Current sensor", 2, 1.30, "Hall type, 30 A", ""),
 ("Solar inputs", "Surge protection set", 2, 1.00, "Varistor plus gas tube, 550 V DC class", "External surge arresters still recommended"),
 ("Solar inputs", "Panel connector pair", 2, 1.50, "MC4-compatible, panel mount", ""),
 ("Solar inputs", "Insulation test circuit", 1, 2.00, "Relay plus high-voltage resistors", "Checks panel insulation to earth before start"),
 ("Output legs", "IGBT, 6 kW leg", 2, 2.40, "650 V 75 A with fast diode, TO-247", "Air-conditioner output; also the grid rectifier"),
 ("Output legs", "IGBT, 2.5 kW and 3.5 kW legs", 4, 1.50, "650 V 40 A with fast diode, TO-247", ""),
 ("Output legs", "IGBT, shared neutral leg", 4, 2.40, "650 V 75 A, low conduction loss, TO-247", "Switches at 50 Hz; two in parallel per position; carries up to 52 A"),
 ("Output legs", "Half-bridge gate driver", 3, 0.60, "650 V bootstrap type", "Three fast legs"),
 ("Output legs", "Isolated gate driver with supply", 2, 1.80, "For the neutral leg", ""),
 ("Output legs", "Filter inductor, 6 kW leg", 1, 9.00, "About 0.7 mH, 28 A", "Custom part"),
 ("Output legs", "Filter inductor, 3.5 kW leg", 1, 6.00, "About 1.2 mH, 16 A", "Custom part"),
 ("Output legs", "Filter inductor, 2.5 kW leg", 1, 5.00, "About 1.5 mH, 12 A", "Custom part"),
 ("Output legs", "Filter capacitor", 3, 1.20, "4.7 µF 305 V AC film, X2", ""),
 ("Output legs", "Current sensor", 3, 1.30, "Hall type, 50 A", "Per-output metering and current limit"),
 ("Output legs", "Output fuse with holder", 3, 0.80, "12 A, 16 A and 32 A ceramic", "Backstop if a transistor fails short"),
 ("Output legs", "Interference filter", 3, 2.50, "Common-mode choke plus capacitors", ""),
 ("Output legs", "Output terminal block set", 1, 4.00, "Three live, neutral, earth", ""),
 ("Grid input", "Grid relay", 2, 5.50, "80 to 90 A, normally open, solar-inverter grade (Hongfa HF167F class)", "Two contacts in series; must open on power loss"),
 ("Grid input", "Current sensor", 1, 1.80, "Hall type, 100 A", ""),
 ("Grid input", "Surge protection set", 1, 1.20, "Two varistors 320 V AC plus gas tube", ""),
 ("Grid input", "Interference filter, 63 A", 1, 6.00, "Common-mode choke plus capacitors", ""),
 ("Grid input", "Inrush limiter with bypass relay", 1, 1.50, "", "For starting from the grid with a flat battery"),
 ("Grid input", "Earth-leakage sensor", 1, 6.00, "DC-sensitive residual current sensor", "Required because the panels are not isolated from the AC side"),
 ("Grid input", "Grid terminal block", 1, 2.50, "16 to 25 mm²", ""),
 ("Control and sensing", "Main control microcontroller", 1, 5.50, "STM32G474 class", "Runs solar, rail and output legs"),
 ("Control and sensing", "Battery-side microcontroller", 1, 2.80, "STM32G431 class", "Runs the battery stage and talks to the modules"),
 ("Control and sensing", "Digital isolator", 3, 0.80, "Reinforced isolation", "Links between the three board zones"),
 ("Control and sensing", "CAN transceiver, module bus", 1, 0.40, "", ""),
 ("Control and sensing", "Isolated CAN transceiver, display link", 1, 1.20, "", ""),
 ("Control and sensing", "Battery current shunt", 1, 3.50, "100 µΩ, 300 A", "Shared for charge counting, protection and metering"),
 ("Control and sensing", "Shunt amplifier", 1, 1.00, "", ""),
 ("Control and sensing", "Voltage sensing networks", 1, 3.00, "High-voltage resistor strings plus amplifiers", "Rail, two solar inputs, three outputs, grid"),
 ("Control and sensing", "Temperature sensor", 8, 0.15, "10 kΩ NTC", "Heatsink, transformers, inductors"),
 ("Control and sensing", "Hardware trip and safety-loop circuit", 1, 1.20, "Comparators, latch, optocoupler", "Stops the power stages without software"),
 ("Control and sensing", "Memory for calibration and logs", 1, 0.30, "", ""),
 ("Control and sensing", "Reverse-polarity indicator", 1, 0.20, "Red LED on the battery side of the breaker", ""),
 ("Control and sensing", "Small passives and protection parts", 1, 18.00, "Resistors, capacitors, diodes", "Lot"),
 ("Internal power supplies", "Main supply, battery-fed", 1, 5.50, "Flyback, about 40 W, several isolated outputs", "Controller, MOSFET and custom transformer"),
 ("Internal power supplies", "Start-up supply from the rail", 1, 4.00, "Small flyback", "Optional: lets the unit start from solar or grid with a flat battery"),
 ("Internal power supplies", "Local regulators", 1, 2.50, "5 V and 3.3 V", "Set"),
 ("Board, cooling, enclosure", "Main circuit board", 1, 38.00, "4-layer, 2 oz copper, about 400 × 350 mm", "Custom part"),
 ("Board, cooling, enclosure", "Heatsink", 1, 18.00, "Aluminium extrusion", ""),
 ("Board, cooling, enclosure", "Fan", 2, 3.50, "92 mm, ball bearing", ""),
 ("Board, cooling, enclosure", "Insulating pads, clips, screws", 1, 5.00, "", "Set"),
 ("Board, cooling, enclosure", "Enclosure", 1, 45.00, "Sheet steel, powder-coated", "Custom part"),
 ("Board, cooling, enclosure", "Internal wiring, glands, labels", 1, 10.00, "", "Lot"),
]

module = [
 ("Board", "Circuit board, ladder shape", 1, 9.00, "2-layer, about 576 × 158 mm", "Custom part; may be split into two 4-cell halves"),
 ("Electronics", "Cell monitor chip", 1, 2.50, "TI BQ7695202 (3 to 16 cells; the version whose 3.3 V output is on at start)", "Measures cells, drives balancing, cuts off without the main controller"),
 ("Electronics", "Module microcontroller", 1, 1.90, "STM32G0B1KBT6", "Reads the monitor chip and reports on the bus; a cheaper CAN-capable part can replace it later"),
 ("Electronics", "Isolated CAN transceiver", 1, 1.20, "ISO1050 or a pin-compatible lower-cost part", "Each module sits at a different voltage"),
 ("Electronics", "Optocoupler", 1, 0.12, "LTV-817S", "Safety loop output"),
 ("Electronics", "Safety loop transistor", 3, 0.03, "BSS138", "Chip discharge fault, chip charge fault, processor alive"),
 ("Electronics", "Lead fuse", 11, 0.08, "1 A fast, surface-mount", "Nine sense leads and two board supply leads"),
 ("Electronics", "Balancing transistor", 8, 0.12, "P-channel, fully on at 1.3 V gate voltage (for example Toshiba SSM3J328R)", "The chip's own switch is limited to 0.1 A, so it drives this transistor"),
 ("Electronics", "Balancing resistor", 16, 0.06, "16 Ω, 2 W; two in parallel per cell", "About 0.4 A per cell"),
 ("Electronics", "Reversed-cell LED with resistor", 8, 0.03, "Red", "Lights only if a cell is fitted backwards"),
 ("Electronics", "Sense filter and clamp set", 9, 0.06, "100 Ω, 220 nF, BAT54-class Schottky diode", "Protects the chip from a reversed cell"),
 ("Electronics", "Temperature sensor", 3, 0.15, "10 kΩ NTC", "Pressed against the bars"),
 ("Electronics", "Status LED, gauge LEDs, button", 1, 0.40, "", "Set"),
 ("Electronics", "Data connector, 6-way locking", 2, 0.45, "", "Data in and data out"),
 ("Electronics", "Supply transistor, diodes and small passives", 1, 1.20, "BCP56, BAS21", "Set"),
 ("Power path", "Link bar", 7, 1.30, "Flexible tin-plated copper, 72 mm pitch, 2 mm thick, 6.5 mm holes", "Commodity part for these cells"),
 ("Power path", "Module terminal bar", 2, 1.80, "Tin-plated copper", "Custom part"),
 ("Power path", "Sense or supply lead with ring", 11, 0.10, "Short flexible lead", ""),
 ("Power path", "Flange nut", 16, 0.08, "M6, serrated flange, no separate washer", "Welded M6 studs with 10.3 mm of thread; tighten to 5 N·m on dry threads (EVE maximum 6 N·m)"),
 ("Power path", "Keyed power connector", 2, 4.50, "200 A energy-storage type, orange and black", ""),
 ("Mechanical", "Clear cover with standoffs", 1, 3.00, "Polycarbonate", ""),
]

other = [
 ("Battery pack", "Module frame set", 4, 18.00, "End plates, threaded rods, insulation sheets", "Applies the clamping force the cells need"),
 ("Battery pack", "Power jumper, module to module", 3, 9.00, "50 mm², keyed plugs both ends", ""),
 ("Battery pack", "Main battery cable", 2, 16.00, "50 mm², 1.5 m, keyed plug one end", "Positive and negative"),
 ("Battery pack", "Data cable", 4, 1.00, "6-way locking", ""),
 ("Battery pack", "Main battery fuse with holder", 1, 28.00, "200 A, 150 V DC or more, high interrupting rating", ""),
 ("Battery pack", "DC breaker", 1, 45.00, "2-pole, 250 A, 150 V DC or more", ""),
 ("Battery pack", "Contact paste, paint marker", 1, 4.00, "", "Lot. Paste on contact faces only. No thread-locking compound: it changes the clamp force at a given torque"),
 ("Display unit", "10.1-inch touch display board", 1, 85.00, "ESP32-P4 with Wi-Fi co-processor, all-in-one board", "Waveshare lists this class at about $80 to $90"),
 ("Display unit", "CAN transceiver and cable to main board", 1, 1.50, "", ""),
 ("Display unit", "Memory card and clock battery", 1, 4.00, "", "History logging; schedules without internet"),
 ("Display unit", "External Wi-Fi antenna", 1, 1.50, "", "If the chosen board supports one"),
 ("Display unit", "Bezel, mounting frame, 2 m cable", 1, 8.00, "", ""),
]

notes = [
 "What these numbers are",
 "All prices are my estimates for quantities in the low hundreds, not supplier quotes. Every candidate part must be checked against its datasheet and current stock before ordering.",
 "Battery cells (32 × EVE LF280K), assembly labour, testing, certification and shipping are not included.",
 "",
 "Design the list is based on",
 "Battery: 32 cells in series in four 8-cell modules, 80 to 117 V.",
 "Battery stage: three 4 kW two-way isolated stages.",
 "Rail: 380 to 470 V when working, following the battery voltage; 500 V maximum, 650 V transistors throughout.",
 "Solar: two tracked inputs, 500 V maximum, about 18 A each.",
 "Outputs: three legs of 2.5, 3.5 and 6 kW that are in step with each other and share one neutral leg. Each leg is shed by software, with no output relays.",
 "Grid: connects through two series relays to the 6 kW leg, which also works backwards as the charger.",
 "",
 "Custom parts",
 "Items marked 'Custom part' have to be designed and made to order: the circuit boards, transformers, inductors, copper bars and enclosure.",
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
    if line in ("What these numbers are", "Design the list is based on", "Custom parts"): c.font = Font(bold=True)
ws4.column_dimensions["A"].width = 110

ws0["A1"] = "Total parts cost, excluding battery cells (USD)"; ws0["A1"].font = Font(bold=True)
ws0["B1"] = "=SUM(D5:D8)"; ws0["B1"].number_format = money; ws0["B1"].font = Font(bold=True)
ws0["A2"] = "Battery cells needed (EVE LF280K, priced separately)"; ws0["B2"] = 32
for c, h in enumerate(["Section", "Quantity", "Cost each (USD)", "Total (USD)", "Notes"], 1):
    cell = ws0.cell(row=4, column=c, value=h); cell.fill = fill; cell.font = Font(bold=True)
pack_rows = [i for i, r in enumerate(other, 4) if r[0] == "Battery pack"]
disp_rows = [i for i, r in enumerate(other, 4) if r[0] == "Display unit"]
srows = [
 ("Main unit (inverter)", 1, "='Main unit'!B1", "Board, power parts, cooling and enclosure"),
 ("Battery module board assembly", 4, "='Battery module'!B1", "Board, bars, connectors and cover for 8 cells"),
 ("Battery pack items", 1, f"=SUM('Pack and display'!E{pack_rows[0]}:E{pack_rows[-1]})", "Frames, cables, main fuse and breaker"),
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
