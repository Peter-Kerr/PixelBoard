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
- +5V rail -> 1000µF bulk cap (C1), matrix power screw terminal (J5), 74HCT245 VCC (U1).
- +5V -> 1N5817 (D1) -> ESP32 **VIN**. D1 stops USB 5V back-feeding the matrix when flashing with power off.
- ESP32 **GPIO26** -> U1 A0→B0 (5V buffer) -> 330Ω (R1) -> matrix **DIN** (J4).
- U1 DIR (pin 1) to +5V (A→B), /OE (pin 19) to GND. Unused inputs A1–A7 (pins 3–9) to GND; outputs B1–B7 (pins 11–17) unconnected.

## Parts list

| Ref | Part | Notes |
|---|---|---|
| — | 70×90 mm double-sided perfboard, 2.54 mm pitch | 24×30 holes |
| J1, J2 | 1×15 female header, 2.54 mm | ESP32 sockets; keeps board removable |
| U1 | 74HCT245 DIP-20 + 20-pin DIP socket | **HCT** (not HC): TTL input threshold accepts 3.3V. (74AHCT125 also works; needs rewiring) |
| C1 | 1000 µF 10 V+ electrolytic, radial 10 mm | Watch polarity |
| C2 | 100 nF ceramic | Across U1 pins 10/20 |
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
 |        [U1 74HCT245 socket]   C2              |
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
| +5V | SW1 terminal B — C1 + — J5-1 — U1-20 — U1-1 (DIR) — C2 — D1 anode — J4-1 |
| ESP_VIN | D1 cathode (band) — J1-15 (VIN) |
| GND | J3 sleeve — C1 − — J5-2 — U1-10 — U1-19 (/OE) — C2 — J1-14 — J2-14 — J4-3 — U1-3..9 |
| LED_DATA_3V3 | J1-9 (GPIO26) — U1-2 (A0) |
| LED_DATA_5V | U1-18 (B0) — R1 |
| MATRIX_DIN | R1 — J4-2 |

J1 = ESP32 left column (EN at pin 1, VIN at 15); J2 = right column (GPIO23 at 1, 3V3 at 15), per DOIT DevKit V1 pinout. **Check against your board's silkscreen.**

## Case (FreeCAD 1.1, full frame)

`freecad/case.py` builds everything from the parameters at the top of the file. Run it with `freecad.exe`, not `freecadcmd.exe`: only a GUI-mode save stores view data, so a headless `.FCStd` opens with every part hidden. `freecad/out/` holds STEP + STL per part, `pixelboard_case.FCStd` (assembly with matrix/board dummies) and `report.txt` (solid validity, overlap and bed-fit checks).

```powershell
& "C:\Program Files\FreeCAD 1.1\bin\freecad.exe" hardware/freecad/case.py     # GUI mode, window closes itself
& "C:\Program Files\FreeCAD 1.1\bin\python.exe" hardware/freecad/render.py   # preview PNGs
```

![exploded](freecad/out/preview_exploded.png)

| Part | Size (mm) | ~PETG | Print orientation |
|---|---|---|---|
| front_shell | 180×180×12.9 | 64 g | Front face down |
| grid | 160.4×160.4×12.4 | 95 g | Wide (stepped) side down; no supports |
| back_shell | 180×180×28 | 133 g | Plate down, open pod up (no supports) |
| pod_lid | 110×94×2.4 | 30 g | Flat |

Overall depth 43 mm. The electronics pod sits flush with the bottom edge, so it doubles as a foot (stands upright on a desk). The pod is open at the back: fit the protoboard (and the bottom-centre M3 case screw) through it, then screw on the vented lid.

**Stack:** diffuser film (bought, laid on the front) → front shell → grid (16×16 cells, 10 mm pitch) → flexible matrix → back shell plate. The matrix is clamped between grid and plate. Pigtail goes through a 30×14 slot into the pod.

**Hardware:** 8× M3 heat-set inserts (4.5 mm hole, 8.5 mm boss, 6 mm deep; the first printed front shell had 4.0 mm, too tight) in the front shell, 8× M3×8 pan-head screws from the back. Pod lid: 4× M3 heat-set inserts in the pod corner posts + 4× M3×6 screws. Protoboard mounts on 4 standoffs (M2.5 self-tapping, 83×63 hole spacing: **check your board**).

**Panel cutouts in the pod:** DC jack Ø8.2 (right wall), KCD1 rocker 19.2×12.9 (left wall), USB slot 14×9 (bottom; set `usb_x` to match where the ESP32 USB lands), 6 vent slots (lid).

**PETG-HF on X1C:** 0.2 mm layers, 3 walls, 15% gyroid, textured PEI. Clearances use `clr=0.3` per side; adjust after a test fit.

**Diffuser:** photographic diffusion film, not printed (backlit print lines were too visible). The grid is full width up to the lip, then its cell walls continue through the window, flush with the front face, so film laid on top sits on the walls and light can't bleed between cells. Film mounting is still to be designed.

**Grid params:** `grid_h` sets the front shell pocket depth: don't change it without reprinting the shell. `grid_top_clr` = gap to the window opening. If the grid doesn't sit flat on the matrix because of SMD caps between LEDs, set `grid_notch_h` (e.g. 1.0).

## Power notes

- Firmware caps the LEDs at about 2A (`MAX_LED_MILLIAMPS` in `include/config.h`), sized for a 5V/3A USB power bank. Raise it for a bigger supply, staying under the jack's 5A.
- Feed matrix power from J5, not through J4 or the ESP32.

## Wearable matrix case (chest-worn)

`freecad/wearable.py` → `freecad/out_wearable/`. Electronics move to the belt pack (below); only wires leave this case. Reuses the printed `front_shell` from `case.py`. Not printed yet.

| Part | Material | Notes |
|---|---|---|
| corner_test | TPU 95A | Print first: check bumper fit and screw on the frame |
| back_tpu | TPU 95A | Chest face down, no supports |
| back_petg | PETG | Temporary back for testing: flush ribs, 4 mm rim instead of full bumper. Chest face down, no supports |
| grid_short | PETG | Replaces `grid`; no supports |

**Stack:** front frame → 0.08 mm film → grid_short → matrix → back_tpu. Ribs stand 0.2 mm proud to press the stack against the frame's lip. Trim film to ~160 mm square (outline of the grid).

**Assembly:** frame face down; film, grid, matrix in. Thread the wires through the bottom slot and cable-tie them to the back, then fit the connector (it won't pass through the slot). 8× M3x8 with 7 mm washers.

**Wire exit:** bottom edge, 45 mm to the viewer's right (wearer's left). Set `EXIT_X` and `BAY` for the other side.

**Wiring:** `freecad/wiring_view.py` renders `wiring_exploded.png` and `wiring_route.png` (pad positions and connector size are placeholders).

![Wearable case, exploded with wiring](freecad/out_wearable/wiring_exploded.png)

## Belt pack (Anker Prime 20K A110B + ESP32 board)

`freecad/beltpack.py` → `freecad/out_beltpack/`. Not printed yet. **Measure the bank first**: overall size is Anker's, but which side is 50/44 mm and the button position are judged from photos (parameters at the top of the script).

![Belt pack layout](freecad/out_beltpack/layout.png)

| Part | Size (mm) | Print orientation (PETG-HF, no supports) |
|---|---|---|
| tray | 235×132×48.5 | Back (body side) down |
| lid | 212×132×5.4 | Outside face down |

**Assembly:** 6× M3 inserts in the tray's posts, lid on with 6× M3x6 or M3x8. Board on the 4 standoffs (M2.5 self-tapping, 83×63). Panel jack in the inner wall, rocker in the right wall. Fit the USB-C plug to the bank *before* lowering it in. Matrix cable: feed through the left hole, cable tie tight around it inside as a stop, then J5/J4.

**Wiring:** bank USB-C → 5V-only trigger cable (3A) → panel jack → rocker → +5V rail. Never use a 9/12/20V trigger cable.

**Belt:** up to 40 mm wide, threaded through both wing slots and behind the pack. No USB opening for the ESP32: take the lid off to flash.
