"""Generate pixelboard.kicad_sch (PixelBoard controller protoboard).

Run:  py -3.12 gen_schematic.py   (writes ../pixelboard.kicad_sch)
Connectivity is by short wire stubs + net labels / power symbols at each pin.
"""
import math
import os
import uuid
from sexpr import Q, dump, find, find1, get_symbol, pins

OUT = os.path.join(os.path.dirname(__file__), "..", "pixelboard.kicad_sch")
PROJECT = "pixelboard"
NS = uuid.UUID("6f1c2a52-6d1e-4b8e-9a51-2a0c7e3f9b10")
ROOT_UUID = str(uuid.uuid5(NS, "root"))
_n = [0]


def uid():
    _n[0] += 1
    return str(uuid.uuid5(NS, f"item{_n[0]}"))


lib_syms = {}
items = []
pwr_count = [0]
STUB = 2.54


def r(v):
    return round(v, 4)


def eff(size=1.27, hide=False, justify=None):
    e = ["effects", ["font", ["size", size, size]]]
    if justify:
        e.append(["justify"] + justify.split())
    if hide:
        e.append(["hide", "yes"])
    return e


class Part:
    def __init__(self, lib_id, ref, value, x, y, unit=1, rot=0, footprint="", hide_ref=False):
        lib, name = lib_id.split(":")
        if lib_id not in lib_syms:
            lib_syms[lib_id] = get_symbol(lib, name)
        self.sym = lib_syms[lib_id]
        self.lib_id, self.ref, self.unit, self.x, self.y, self.rot = lib_id, ref, unit, x, y, rot
        self.pins = {p["number"]: p for p in pins(self.sym) if p["unit"] in (0, unit)}
        props = {p[1]: p for p in find(self.sym, "property")}
        node = ["symbol", ["lib_id", Q(lib_id)], ["at", x, y, rot], ["unit", unit],
                ["exclude_from_sim", "no"], ["in_bom", "no" if ref.startswith("#") else "yes"],
                ["on_board", "yes"], ["dnp", "no"], ["uuid", Q(uid())]]
        for key, val in (("Reference", ref), ("Value", value), ("Footprint", footprint),
                         ("Datasheet", "")):
            lp = props.get(key)
            px, py = (float(find1(lp, "at")[1]), float(find1(lp, "at")[2])) if lp else (0, 0)
            hidden = key in ("Footprint", "Datasheet") or (key == "Reference" and hide_ref)
            if lp is not None and find1(find1(lp, "effects") or [], "hide"):
                hidden = hidden or key != "Value"
            t = math.radians(rot)  # screen-space CCW rotation of the field offset
            ox, oy = px, -py
            ox, oy = ox * math.cos(t) + oy * math.sin(t), -ox * math.sin(t) + oy * math.cos(t)
            node.append(["property", Q(key), Q(val), ["at", r(x + ox), r(y + oy), 0],
                         eff(hide=hidden)])
        for num in self.pins:
            node.append(["pin", Q(num), ["uuid", Q(uid())]])
        node.append(["instances", ["project", Q(PROJECT),
                     ["path", Q("/" + ROOT_UUID), ["reference", Q(ref)], ["unit", unit]]]])
        items.append(node)

    def end(self, num):
        p = self.pins[str(num)]
        return r(self.x + p["x"]), r(self.y - p["y"]), p["angle"]

    def connect(self, num, net):
        """Stub outward from pin, then label or power symbol."""
        x, y, a = self.end(num)
        out = math.radians((a + 180) % 360)
        dx, dy = math.cos(out), -math.sin(out)
        sx, sy = r(x + dx * STUB), r(y + dy * STUB)
        wire(x, y, sx, sy)
        if net in ("+5V", "GND"):
            o = int((a + 180) % 360)  # stub direction (0=right, 90=up, 180=left, 270=down)
            # rotate symbol so it points along the stub on horizontal pins
            rot = {"GND": {0: 90, 180: 270}, "+5V": {0: 270, 180: 90}}[net].get(o, 0)
            power(net, sx, sy, rot=rot)
        else:
            label(net, sx, sy, (a + 180) % 360)

    def nc(self, num):
        x, y, _ = self.end(num)
        items.append(["no_connect", ["at", x, y], ["uuid", Q(uid())]])


def wire(x1, y1, x2, y2):
    items.append(["wire", ["pts", ["xy", x1, y1], ["xy", x2, y2]],
                  ["stroke", ["width", 0], ["type", "default"]], ["uuid", Q(uid())]])


def label(net, x, y, angle):
    just = {0: "left bottom", 90: "left bottom", 180: "right bottom", 270: "right bottom"}[int(angle)]
    items.append(["label", Q(net), ["at", x, y, int(angle)], eff(justify=just), ["uuid", Q(uid())]])


def power(net, x, y, rot=0, lib="power"):
    pwr_count[0] += 1
    if net == "PWR_FLAG":
        Part("power:PWR_FLAG", f"#FLG{pwr_count[0]:02d}", "PWR_FLAG", x, y, rot=rot, hide_ref=True)
    else:
        Part(f"power:{net}", f"#PWR{pwr_count[0]:02d}", net, x, y, rot=rot, hide_ref=True)


def text(s, x, y, size=1.27, justify="left bottom"):
    items.append(["text", Q(s), ["exclude_from_sim", "no"], ["at", x, y, 0],
                  eff(size=size, justify=justify), ["uuid", Q(uid())]])


# ---------------------------------------------------------------- ESP32 sockets
# DOIT ESP32 DevKit V1, 30-pin, antenna up, USB down. Verify against board silkscreen!
ESP_L = ["EN", "VP/GPIO36", "VN/GPIO39", "GPIO34", "GPIO35", "GPIO32", "GPIO33", "GPIO25",
         "GPIO26", "GPIO27", "GPIO14", "GPIO12", "GPIO13", "GND", "VIN"]
ESP_R = ["GPIO23", "GPIO22", "TX0/GPIO1", "RX0/GPIO3", "GPIO21", "GPIO19", "GPIO18", "GPIO5",
         "TX2/GPIO17", "RX2/GPIO16", "GPIO4", "GPIO2", "GPIO15", "GND", "3V3"]
SOCK_FP = "Connector_PinSocket_2.54mm:PinSocket_1x15_P2.54mm_Vertical"

text("ESP32 DevKit V1 (30-pin) - female header sockets", 30.48, 60.96, 2.0)
text("Pin order per DOIT DevKit V1; verify against board silkscreen", 30.48, 64.77)
for ref, val, names, x, y in (("J1", "ESP32 left header", ESP_L, 68.58, 93.98),
                              ("J2", "ESP32 right header", ESP_R, 68.58, 167.64)):
    j = Part("Connector_Generic:Conn_01x15", ref, val, x, y, footprint=SOCK_FP)
    for i, nm in enumerate(names, start=1):
        px, py, _ = j.end(i)
        text(f"{i:>2} {nm}", r(x + 5.08), r(py + 0.6), 1.0)
        if nm == "GND":
            j.connect(i, "GND")
        elif nm == "VIN":
            j.connect(i, "ESP_VIN")
        elif nm == "GPIO26":
            j.connect(i, "LED_DATA_3V3")
        else:
            j.nc(i)

# ---------------------------------------------------------------- Power input
text("5V input, switch, bulk cap, ESP32 feed", 139.7, 45.72, 2.0)
J3 = Part("Connector:Barrel_Jack", "J3", "DC jack 5.5x2.1 panel (case wall)", 147.32, 66.04,
          footprint="Connector_Wire:SolderWire-1sqmm_1x02_P5.4mm_D1.4mm_OD2.7mm")
J3.connect(1, "VIN_RAW")
J3.connect(2, "GND")
SW1 = Part("Switch:SW_SPST", "SW1", "Rocker KCD1 6A panel (case wall)", 190.5, 66.04,
           footprint="Connector_Wire:SolderWire-1sqmm_1x02_P5.4mm_D1.4mm_OD2.7mm")
SW1.connect(1, "VIN_RAW")
SW1.connect(2, "+5V")
C1 = Part("Device:C_Polarized", "C1", "1000uF 10V", 223.52, 66.04,
          footprint="Capacitor_THT:CP_Radial_D10.0mm_P5.00mm")
C1.connect(1, "+5V")
C1.connect(2, "GND")
D1 = Part("Device:D_Schottky", "D1", "1N5817", 256.54, 66.04,
          footprint="Diode_THT:D_DO-41_SOD81_P10.16mm_Horizontal")
D1.connect(2, "+5V")      # anode
D1.connect(1, "ESP_VIN")  # cathode -> ESP32 VIN (blocks USB back-feed into matrix rail)
# power flags
power("+5V", 297.18, 63.5)
power("PWR_FLAG", 297.18, 63.5, rot=180)
power("GND", 312.42, 63.5)
power("PWR_FLAG", 312.42, 63.5)
power("PWR_FLAG", 327.66, 63.5)
label("VIN_RAW", 327.66, 63.5, 0)

# ---------------------------------------------------------------- Level shifter
text("3.3V -> 5V data buffer, series resistor, matrix outputs", 139.7, 109.22, 2.0)
U1 = Part("74xx:74LS245", "U1", "74HCT245", 152.4, 137.16,
          footprint="Package_DIP:DIP-20_W7.62mm_Socket")
# DIR is hard-wired A->B, so retype the bidirectional (tri-state) pins: A=input, B=output.
for pn in (p for sub in find(lib_syms["74xx:74LS245"], "symbol") for p in find(sub, "pin")):
    nm = find1(pn, "name")
    if nm and str(nm[1])[:1] in "AB" and str(nm[1])[1:].isdigit():
        pn[1] = "input" if str(nm[1])[0] == "A" else "output"
U1.connect(2, "LED_DATA_3V3")   # A0
U1.connect(18, "LED_DATA_5V")   # B0
U1.connect(1, "+5V")            # DIR high -> A to B
U1.connect(19, "GND")           # /CE active low -> always enabled
# unused A inputs (pins 3-9) tied low via one vertical bus + single GND symbol
_ends = []
for p in range(3, 10):
    x, y, _ = U1.end(p)
    wire(x, y, r(x - 2 * STUB), y)
    _ends.append((r(x - 2 * STUB), y))
for (x1, y1), (x2, y2) in zip(_ends, _ends[1:]):
    wire(x1, y1, x2, y2)
power("GND", _ends[-1][0], _ends[-1][1], rot=270)  # points left, clear of pin 1/19
for p in range(11, 18):         # unused B outputs
    U1.nc(p)
U1.connect(20, "+5V")
U1.connect(10, "GND")
R1 = Part("Device:R", "R1", "330", 185.42, 129.54,
          footprint="Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal")
R1.connect(1, "LED_DATA_5V")
R1.connect(2, "MATRIX_DIN")
C2 = Part("Device:C", "C2", "100nF", 236.22, 129.54,
          footprint="Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P5.00mm")
C2.connect(1, "+5V")
C2.connect(2, "GND")
J4 = Part("Connector_Generic:Conn_01x03", "J4", "Matrix data (to JST-SM pigtail)", 284.48, 129.54,
          footprint="Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical")
J4.connect(1, "+5V")
J4.connect(2, "MATRIX_DIN")
J4.connect(3, "GND")
J5 = Part("Connector:Screw_Terminal_01x02", "J5", "Matrix power (screw)", 284.48, 152.4,
          footprint="TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-3-2-5.08_1x02_P5.08mm_Horizontal")
J5.connect(1, "+5V")
J5.connect(2, "GND")

# ---------------------------------------------------------------- Notes
notes = [
    "NOTES",
    "1. Matrix current: up to ~15A at full white. Barrel jack ~5A max: cap power in firmware",
    "   (FastLED.setMaxPowerInVoltsAndMilliamps) or keep brightness low. Use 18AWG+ for 5V/GND to matrix.",
    "2. J5 carries matrix power; J4 is data (+5V/GND on J4 is reference only, not the main feed).",
    "3. D1 stops USB 5V back-feeding the matrix rail when flashing with the switch off.",
    "4. U1 must be 74HCT245 (not HC): TTL input threshold accepts the ESP32 3.3V signal at 5V VCC.",
    "5. C1 close to J5; C2 across U1 pins 10/20.",
]
for i, s in enumerate(notes):
    text(s, 297.18, 177.8 + i * 3.81, 1.5 if i == 0 else 1.27)

# ---------------------------------------------------------------- Assemble
sch = ["kicad_sch", ["version", 20250114], ["generator", Q("eeschema")],
       ["generator_version", Q("9.0")], ["uuid", Q(ROOT_UUID)], ["paper", Q("A3")],
       ["title_block", ["title", Q("PixelBoard controller (protoboard)")],
        ["date", Q("2026-12-13")], ["rev", Q("A")], ["company", Q("PixelBoard")],
        ["comment", 1, Q("ESP32 DevKit V1 30-pin + 16x16 WS2812B matrix")]],
       ["lib_symbols"] + list(lib_syms.values())]
sch += items
sch.append(["sheet_instances", ["path", Q("/"), ["page", Q("1")]]])
sch.append(["embedded_fonts", "no"])

with open(OUT, "w", encoding="utf-8", newline="\n") as f:
    f.write(dump(sch) + "\n")
print("wrote", os.path.abspath(OUT))
