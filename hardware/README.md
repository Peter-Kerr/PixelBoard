# PixelBoard hardware

Controller protoboard + (later) 3D-printed full-frame clamshell case.

| Path | What |
|---|---|
| `kicad/pixelboard.kicad_pro` / `.kicad_sch` | KiCad 10 project + schematic (ERC clean) |
| `kicad/pixelboard_schematic.pdf` | Printable schematic |
| `kicad/bom.csv` | BOM exported from schematic |
| `kicad/tools/gen_schematic.py` | Generates the schematic: edit this, not the `.kicad_sch` |

Regenerate + check (KiCad 10 installed):

```powershell
cd hardware/kicad
py -3.12 tools/gen_schematic.py
& "C:\Program Files\KiCad\10.0\bin\kicad-cli.exe" sch erc --severity-all pixelboard.kicad_sch
& "C:\Program Files\KiCad\10.0\bin\kicad-cli.exe" sch export pdf -o pixelboard_schematic.pdf pixelboard.kicad_sch
```

## Circuit summary

- 5V panel barrel jack (J3) -> panel rocker switch (SW1) -> **+5V rail**.
- +5V rail -> 1000µF bulk cap (C1), matrix power screw terminal (J5), 74AHCT125 VCC (U1).
- +5V -> 1N5817 (D1) -> ESP32 **VIN**. D1 stops USB 5V back-feeding the matrix when flashing with power off.
- ESP32 **GPIO26** -> U1 gate A (5V buffer) -> 330Ω (R1) -> matrix **DIN** (J4).
- Unused U1 gates: inputs and /OE tied to GND.

## Parts list

| Ref | Part | Notes |
|---|---|---|
| — | 70×90 mm double-sided perfboard, 2.54 mm pitch | 24×30 holes |
| J1, J2 | 1×15 female header, 2.54 mm | ESP32 sockets; keeps board removable |
| U1 | 74AHCT125 DIP-14 + 14-pin DIP socket | **AHCT** (not HC): TTL input threshold |
| C1 | 1000 µF 10 V+ electrolytic, radial 10 mm | Watch polarity |
| C2 | 100 nF ceramic | Across U1 pins 7/14 |
| D1 | 1N5817 Schottky | Band (cathode) toward ESP32 VIN |
| R1 | 330 Ω ¼ W | Close to J4 |
| J3 | 5.5×2.1 mm panel-mount DC jack | Mounts in case wall; ≤5 A |
| SW1 | KCD1 rocker, 6 A | Mounts in case wall |
| J4 | 1×3 male header (or JST-SM 3p female pigtail) | Data to matrix |
| J5 | 2-pos screw terminal, 5.08 mm | Matrix 5V/GND feed |
| — | 18 AWG wire (power), 24 AWG (signals) | |

## Protoboard placement (70×90 mm, USB edge toward case opening)

```
 +-----------------------------------------------+
 | [J5 screw]   [C1 1000uF]          [J4 data]    |  <- matrix-side edge
 |                                    R1 330     |
 |  +5V bus ===================================  |
 |  GND bus ===================================  |
 |        [U1 74AHCT125 socket]  C2              |
 |                                               |
 |   J1 ::::::::::::::: (15)                     |
 |            ESP32 DevKit V1                    |
 |   J2 ::::::::::::::: (15)                     |
 |   D1 ->|- VIN                                  |
 |  (wires to panel J3 jack + SW1 rocker)  [USB] |  <- USB edge
 +-----------------------------------------------+
```

- **Measure your ESP32 pin-row spacing** before soldering J1/J2 (DevKit V1 30-pin boards vary: commonly 25.4 mm = 10 holes apart).
- Run +5V and GND as bare-wire buses along the board with 18 AWG between J5, C1 and the jack/switch leads.
- Keep the GPIO26 -> U1 -> R1 -> J4 path short.

## Wiring checklist (net by net)

| Net | Connect |
|---|---|
| VIN_RAW | J3 + (centre pin) — SW1 terminal A |
| +5V | SW1 terminal B — C1 + — J5-1 — U1-14 — C2 — D1 anode — J4-1 |
| ESP_VIN | D1 cathode (band) — J1-15 (VIN) |
| GND | J3 sleeve — C1 − — J5-2 — U1-7 — C2 — J1-14 — J2-14 — J4-3 — U1-1,4,5,9,10,12,13 |
| LED_DATA_3V3 | J1-9 (GPIO26) — U1-2 (1A) |
| LED_DATA_5V | U1-3 (1Y) — R1 |
| MATRIX_DIN | R1 — J4-2 |

J1 = ESP32 left column (EN at pin 1, VIN at 15); J2 = right column (GPIO23 at 1, 3V3 at 15), per DOIT DevKit V1 pinout. **Check against your board's silkscreen.**

## Power notes

- A full-white 16×16 panel can draw ~15 A; the 5.5×2.1 jack is rated ~5 A. Until the firmware gets a power cap (`FastLED.setMaxPowerInVoltsAndMilliamps(5, 4000)`), keep brightness low.
- Feed matrix power from J5, not through J4 or the ESP32.
