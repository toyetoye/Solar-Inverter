# Battery module board: layout scripts

The board layout is generated, like the schematic. The finished board is `../kicad/battery-module.kicad_pcb`; open it in KiCad 9 with the project in that folder.

| Script | What it does |
|---|---|
| `make_pcb.py` | Reads the schematic, loads the footprints and places them: fixed positions for connectors, chips and the balancing parts, and each small part next to the pins it connects to |
| `route_pcb.py` | Routes the tracks on a 0.25 mm grid across two layers, adds ground fills, and copies the board and its rules into `../kicad/` |
| `make_jlcpcb.py` | Writes the manufacturing files in `../jlcpcb/` |

After routing, run KiCad's own check. It is the judge of the result:

```bash
kicad-cli pcb drc --schematic-parity --severity-all ../kicad/battery-module.kicad_pcb
```

The router is deliberately simple. It keeps 0.2 mm between different nets, uses 0.25 mm tracks (0.5 mm where balancing current flows), reserves a lane in front of each fine-pitch chip pin, and retries in a different order when a connection cannot be made. It does not optimise track length or tidy corners.
