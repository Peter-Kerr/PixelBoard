"""PixelBoard full-frame clamshell case - parametric FreeCAD script (FreeCAD 1.1).

Run (GUI mode so the FCStd opens with visible, coloured objects; window closes when done):
    "C:/Program Files/FreeCAD 1.1/bin/freecad.exe" hardware/freecad/case.py
freecadcmd.exe also works for STEP/STL, but its FCStd opens with every object hidden.
Outputs (hardware/freecad/out/): <part>.step, <part>.stl, pixelboard_case.FCStd

Coordinates (mm): X right, Y up (display plane), Z toward the viewer.
z = 0 is the back face of the matrix PCB / seam between front and back shells.

Stack, front to back:
  front shell (bezel + insert bosses)  |  diffuser (swappable)  |  grid (16x16 cells)
  | flexible 160x160 matrix |  back shell (plate + electronics pod = foot)
"""
import os
import sys
import FreeCAD as App
import Part
import Mesh

V = App.Vector
HERE = os.path.dirname(os.path.abspath(sys.argv[-1] if sys.argv[-1].endswith(".py") else __file__))
OUT = os.path.join(HERE, "out")
os.makedirs(OUT, exist_ok=True)

# ------------------------------------------------------------------ parameters
P = dict(
    # matrix
    mat=160.0, mat_pcb=0.5, pitch=10.0, n=16,
    # fit / printer (PETG-HF on X1C)
    clr=0.3,            # sliding clearance per side
    # front shell
    outer=180.0,        # outer square size
    wall_out=2.4, wall_in=2.0, lip=1.6, window_inset=1.0,
    # grid
    grid_h=10.0,        # LED-to-diffuser distance; tune for blur
    grid_wall=1.2,
    grid_notch_h=0.0,   # >0 cuts notches under walls to clear SMD caps
    # diffuser
    diff_t=0.8,         # total diffuser stack height (fixed: front shell depends on it)
    diff_win_t=0.4,     # light-path thickness over each cell; ribs behind grid walls make up diff_t
    diff_variants=(0.4, 0.6),  # extra diffuser_<t>.stl exports for A/B testing
    # fasteners: M3 heat-set inserts in front shell, M3x8 screws from back
    insert_d=4.0, insert_depth=6.0, boss_d=8.0, screw_clear=3.4,
    # back shell
    plate_t=2.4,
    pod_w=110.0, pod_h=94.0, pod_d=28.0, pod_wall=2.4,  # pod flush with bottom edge; open back
    lid_t=2.4, lid_post_d=8.0,          # screw-on pod lid; M3 inserts in 4 corner posts
    wire_slot=(30.0, 14.0), wire_slot_y=-45.0,          # matrix pigtail pass-through
    # protoboard 70x90 (landscape), mount holes (verify on your board)
    pb_w=90.0, pb_h=70.0, pb_t=1.6, pb_hole_dx=83.0, pb_hole_dy=63.0,
    standoff_h=5.0, standoff_d=6.0, standoff_hole=2.2,  # M2.5 self-tap
    # panel parts
    jack_d=8.2,                       # 5.5x2.1 panel jack (M8 thread)
    rocker=(19.2, 12.9),              # KCD1 cutout
    usb_slot=(14.0, 9.0), usb_x=-20.0,  # on pod bottom face; align with ESP32 USB
    vent=(30.0, 2.5), vent_n=6,
)
p = type("P", (), P)

half_o = p.outer / 2
pocket = p.mat + 2 * p.clr                   # grid/diffuser/matrix pocket
part_sq = p.mat + 2 * (p.clr - 0.1)          # grid & diffuser outline (0.1 net gap)
z_grid0 = p.mat_pcb
z_diff0 = z_grid0 + p.grid_h
z_lip0 = z_diff0 + p.diff_t
z_front = z_lip0 + p.lip
boss_r = (pocket / 2 + half_o) / 2           # boss ring centre radius
boss_xy = [(sx * boss_r, sy * boss_r) for sx in (-1, 1) for sy in (-1, 1)] + \
          [(0, boss_r), (0, -boss_r), (boss_r, 0), (-boss_r, 0)]


def box(x0, y0, z0, x1, y1, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def cbox(cx, cy, w, h, z0, z1):
    return box(cx - w / 2, cy - h / 2, z0, cx + w / 2, cy + h / 2, z1)


def cyl(cx, cy, d, z0, z1):
    return Part.makeCylinder(d / 2, z1 - z0, V(cx, cy, z0))


def fuse_all(shapes):
    s = shapes[0]
    for o in shapes[1:]:
        s = s.fuse(o)
    return s.removeSplitter()


def cut_all(base, tools):
    return base.cut(fuse_all(tools)).removeSplitter() if tools else base


# ------------------------------------------------------------------ front shell
def front_shell():
    body = cbox(0, 0, p.outer, p.outer, 0, z_front)
    pocket_cut = cbox(0, 0, pocket, pocket, 0, z_lip0)
    window = cbox(0, 0, p.mat - 2 * p.window_inset, p.mat - 2 * p.window_inset, 0, z_front + 1)
    # lightening channel in the frame ring, open to the back, keeps 2 mm front skin
    ch_out = p.outer - 2 * p.wall_out
    ch_in = pocket + 2 * p.wall_in
    channel = cbox(0, 0, ch_out, ch_out, 0, z_front - 2.0).cut(cbox(0, 0, ch_in, ch_in, 0, z_front))
    bosses = fuse_all([cyl(x, y, p.boss_d, 0, z_front) for x, y in boss_xy])
    channel = channel.cut(bosses)
    shell = cut_all(body, [pocket_cut, window, channel])
    holes = [cyl(x, y, p.insert_d, 0, p.insert_depth) for x, y in boss_xy]
    return cut_all(shell, holes)


# ------------------------------------------------------------------ grid
def walls(z0, z1):
    s = part_sq
    outer = cbox(0, 0, s, s, z0, z1)
    inner = cbox(0, 0, s - 2 * p.grid_wall, s - 2 * p.grid_wall, z0, z1)
    shapes = [outer.cut(inner)]
    for k in range(1, p.n):
        c = -p.mat / 2 + k * p.pitch
        shapes.append(cbox(c, 0, p.grid_wall, s - p.grid_wall, z0, z1))
        shapes.append(cbox(0, c, s - p.grid_wall, p.grid_wall, z0, z1))
    return fuse_all(shapes)


def grid():
    g = walls(z_grid0, z_diff0)
    if p.grid_notch_h > 0:  # notches at wall crossings to clear components
        notches = [cbox(-p.mat / 2 + i * p.pitch, -p.mat / 2 + j * p.pitch, 3, 3,
                        z_grid0, z_grid0 + p.grid_notch_h)
                   for i in range(1, p.n) for j in range(1, p.n)]
        g = cut_all(g, notches)
    return g


# ------------------------------------------------------------------ diffuser
def diffuser(win_t=None):
    """Front sheet win_t thick + ribs over grid walls up to full diff_t (keeps stack height)."""
    t = min(win_t or p.diff_win_t, p.diff_t)
    sheet = cbox(0, 0, part_sq, part_sq, z_lip0 - t, z_lip0)
    if p.diff_t - t < 0.01:
        return sheet
    return sheet.fuse(walls(z_diff0, z_lip0 - t + 0.01)).removeSplitter()


# ------------------------------------------------------------------ back shell
pod_y1 = -half_o + p.pod_h            # pod top edge (y)
pod_cy = -half_o + p.pod_h / 2
z_pod_back = -p.plate_t - p.pod_d     # outer back face of pod (lid)
_lx = p.pod_w / 2 - p.pod_wall - p.lid_post_d / 2 + 1   # posts merge into corner walls
_ly = p.pod_h / 2 - p.pod_wall - p.lid_post_d / 2 + 1
lid_xy = [(sx * _lx, pod_cy + sy * _ly) for sx in (-1, 1) for sy in (-1, 1)]


def back_shell():
    plate = cbox(0, 0, p.outer, p.outer, -p.plate_t, 0)
    z_rim = z_pod_back + p.lid_t          # pod rim; lid sits on it
    pod_o = cbox(0, pod_cy, p.pod_w, p.pod_h, z_rim, -p.plate_t + 0.01)
    pod_i = cbox(0, pod_cy, p.pod_w - 2 * p.pod_wall, p.pod_h - 2 * p.pod_wall,
                 z_rim - 1, -p.plate_t)  # open back for board access; keep plate: it backs the matrix
    body = plate.fuse(pod_o).removeSplitter()
    # standoffs from plate backwards, inside pod
    pb_cy = pod_cy
    so_xy = [(sx * p.pb_hole_dx / 2, pb_cy + sy * p.pb_hole_dy / 2) for sx in (-1, 1) for sy in (-1, 1)]
    stand = fuse_all([cyl(x, y, p.standoff_d, -p.plate_t - p.standoff_h, -p.plate_t + 0.5) for x, y in so_xy])
    posts = fuse_all([cyl(x, y, p.lid_post_d, z_rim, -p.plate_t + 0.5) for x, y in lid_xy])
    body = body.cut(pod_i).fuse(stand).fuse(posts).removeSplitter()
    tools = [cyl(x, y, p.screw_clear, -p.plate_t - 1, 1) for x, y in boss_xy]
    tools += [cyl(x, y, p.standoff_hole, -p.plate_t - p.standoff_h - 1, -p.plate_t - 0.6) for x, y in so_xy]
    tools += [cyl(x, y, p.insert_d, z_rim - 1, z_rim + p.insert_depth) for x, y in lid_xy]
    # matrix pigtail pass-through (plate, inside pod)
    tools.append(cbox(0, p.wire_slot_y, p.wire_slot[0], p.wire_slot[1], -p.plate_t - 1, 1))
    zc = (z_pod_back + -p.plate_t) / 2   # mid-depth of pod
    # DC jack: right wall
    xr = p.pod_w / 2
    jack = Part.makeCylinder(p.jack_d / 2, p.pod_wall + 2, V(xr - p.pod_wall - 1, pod_cy + 15, zc), V(1, 0, 0))
    tools.append(jack)
    # rocker: left wall (long side along Y)
    tools.append(box(-xr - 1, pod_cy + 15 - p.rocker[0] / 2, zc - p.rocker[1] / 2,
                     -xr + p.pod_wall + 1, pod_cy + 15 + p.rocker[0] / 2, zc + p.rocker[1] / 2))
    # USB slot: bottom wall
    tools.append(box(p.usb_x - p.usb_slot[0] / 2, -half_o - 1, zc - p.usb_slot[1] / 2,
                     p.usb_x + p.usb_slot[0] / 2, -half_o + p.pod_wall + 1, zc + p.usb_slot[1] / 2))
    return cut_all(body, tools)


# ------------------------------------------------------------------ pod lid (vented, screws to posts)
def pod_lid():
    lid = cbox(0, pod_cy, p.pod_w, p.pod_h, z_pod_back, z_pod_back + p.lid_t)
    tools = [cyl(x, y, p.screw_clear, z_pod_back - 1, z_pod_back + p.lid_t + 1) for x, y in lid_xy]
    for i in range(p.vent_n):
        vy = pod_cy - (p.vent_n - 1) * 6 / 2 + i * 6
        tools.append(cbox(0, vy, p.vent[0], p.vent[1], z_pod_back - 1, z_pod_back + p.lid_t + 1))
    return cut_all(lid, tools)


# ------------------------------------------------------------------ reference dummies (not printed)
def dummies():
    mat = cbox(0, 0, p.mat, p.mat, 0, p.mat_pcb)
    leds = fuse_all([cbox(-p.mat / 2 + (i + .5) * p.pitch, -p.mat / 2 + (j + .5) * p.pitch, 5, 5,
                          p.mat_pcb, p.mat_pcb + 1.6) for i in range(p.n) for j in range(p.n)])
    zb = -p.plate_t - p.standoff_h
    board = cbox(0, pod_cy, p.pb_w, p.pb_h, zb - p.pb_t, zb)
    esp = cbox(-5, pod_cy - 5, 51.5, 28.3, zb - p.pb_t - 14.0, zb - p.pb_t)  # sockets+devkit envelope
    return dict(matrix=mat.fuse(leds), protoboard=board, esp32_envelope=esp)


# ------------------------------------------------------------------ build + export
parts = dict(front_shell=front_shell(), grid=grid(), diffuser=diffuser(), back_shell=back_shell(), pod_lid=pod_lid())
dm = dummies()

doc = App.newDocument("pixelboard_case")
for name, shp in list(parts.items()) + list(dm.items()):
    o = doc.addObject("Part::Feature", name)
    o.Shape = shp
doc.recompute()
fcstd = os.path.join(OUT, "pixelboard_case.FCStd")
LAUNCHED = sys.argv[-1].endswith("case.py")  # run as `freecad.exe case.py` (not as a macro)
if App.GuiUp:
    # Only a GUI save writes view data; headless-saved FCStd files open with every object hidden.
    import FreeCADGui as Gui
    COLORS = dict(front_shell=(0.2, 0.2, 0.22), grid=(0.85, 0.85, 0.85), diffuser=(0.97, 0.97, 1.0),
                  back_shell=(0.3, 0.42, 0.6), pod_lid=(0.3, 0.5, 0.7), matrix=(0.1, 0.35, 0.1), protoboard=(0.75, 0.6, 0.3),
                  esp32_envelope=(0.2, 0.2, 0.6))
    for o in doc.Objects:
        vo = o.ViewObject
        vo.Visibility = True
        vo.ShapeColor = COLORS[o.Name]
        if o.Name in dm or o.Name == "diffuser":
            vo.Transparency = 60
    Gui.activeDocument().activeView().viewIsometric()
    Gui.SendMsgToActiveView("ViewFit")
else:
    print("WARNING: headless run - pixelboard_case.FCStd objects will open hidden in the GUI. "
          "Run with freecad.exe (not freecadcmd) for a GUI-ready file.")
doc.saveAs(fcstd)

report = []
for name, shp in parts.items():
    Part.export([doc.getObject(name)], os.path.join(OUT, f"{name}.step"))
    mesh = Mesh.Mesh()
    mesh.addFacets(shp.tessellate(0.05))
    mesh.write(os.path.join(OUT, f"{name}.stl"))
    bb = shp.BoundBox
    report.append(f"{name:<12} valid={shp.isValid()} solids={len(shp.Solids)} "
                  f"vol={shp.Volume/1000:.1f}cm3 (~{shp.Volume/1000*1.27:.0f} g PETG) "
                  f"bbox={bb.XLength:.1f}x{bb.YLength:.1f}x{bb.ZLength:.1f}")
for t in p.diff_variants:   # A/B diffuser variants (STL only)
    v = diffuser(t)
    m = Mesh.Mesh(); m.addFacets(v.tessellate(0.05))
    m.write(os.path.join(OUT, f"diffuser_{t:.1f}.stl"))
    report.append(f"diffuser_{t:.1f} valid={v.isValid()} solids={len(v.Solids)} "
                  f"vol={v.Volume/1000:.1f}cm3 window {t} mm, ribs to {p.diff_t} mm")

# interference checks (volume of overlap, should be ~0)
allp = dict(parts, **dm)
pairs = [("front_shell", "grid"), ("front_shell", "diffuser"), ("grid", "diffuser"),
         ("front_shell", "back_shell"), ("grid", "matrix"), ("back_shell", "matrix"),
         ("front_shell", "matrix"), ("back_shell", "protoboard"), ("back_shell", "esp32_envelope"),
         ("pod_lid", "back_shell"), ("pod_lid", "protoboard"), ("pod_lid", "esp32_envelope")]
for a, b in pairs:
    ov = allp[a].common(allp[b]).Volume
    report.append(f"overlap {a:<12} x {b:<15} {ov:8.3f} mm3 {'OK' if ov < 0.01 else 'CLASH'}")
bed = 256
for name, shp in parts.items():
    bb = shp.BoundBox
    fits = max(bb.XLength, bb.YLength) <= bed and min(bb.XLength, bb.YLength, bb.ZLength) <= bed
    report.append(f"bed fit {name:<12} {'OK' if fits else 'TOO BIG'}")
report.append(f"stack: grid z {z_grid0}..{z_diff0}, diffuser ..{z_lip0}, front face {z_front}, "
              f"pod back {z_pod_back}; overall depth {z_front - z_pod_back:.1f} mm")
txt = "\n".join(report)
print(txt)
open(os.path.join(OUT, "report.txt"), "w").write(txt + "\n")
if App.GuiUp and LAUNCHED:
    os._exit(0)
