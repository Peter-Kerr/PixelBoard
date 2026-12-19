"""PixelBoard chest-worn matrix case - parametric FreeCAD script (FreeCAD 1.1).

Run:  "C:/Program Files/FreeCAD 1.1/bin/freecad.exe" hardware/freecad/wearable.py
Reuses the printed front frame (out/front_shell.step from case.py). New parts, in out_wearable/:
  back_tpu     TPU 95A back + bumper. Flat chest face on the bed, no supports.
  grid_short   PETG grid; clamps the diffuser film against the back of the frame's lip.
  back_petg    temporary rigid PETG back for testing: flush ribs, low locating rim.
  corner_test  one corner of back_tpu, to prove fit on the frame before the full print.

Coordinates as case.py (mm): Y up, Z toward the viewer, z = 0 is the back of the matrix / frame.
Electronics live in a separate belt pack; only wires leave this case.
"""
import os
import sys
import FreeCAD as App
import Part
import Mesh

V = App.Vector
HERE = os.path.dirname(os.path.abspath(sys.argv[-1] if sys.argv[-1].endswith(".py") else __file__))
OUT = os.path.join(HERE, "out_wearable")
os.makedirs(OUT, exist_ok=True)

# ---- must match the printed front frame (case.py)
OUTER, POCKET, MAT, PCB = 180.0, 160.6, 160.0, 0.5
Z_LIP, Z_FRONT = 11.3, 12.9
WALL_IN, WALL_OUT = 2.0, 2.4
BOSS_R = (POCKET / 2 + OUTER / 2) / 2
BOSS = [(sx * BOSS_R, sy * BOSS_R) for sx in (-1, 1) for sy in (-1, 1)] + \
       [(0, BOSS_R), (0, -BOSS_R), (BOSS_R, 0), (-BOSS_R, 0)]

# ---- grid / film
FILM = 0.08
GRID_WALL, GRID_SQ = 1.2, 160.4
Z_GRID_TOP = Z_LIP - 0.1            # 0.1 slot for the film; the TPU preload closes the rest

# ---- TPU back
PLATE = 3.0
RIB_H = 5.0                         # wire space + air gap between plate and matrix
RIB_T = 1.6
PRELOAD = 0.2                       # ribs stand proud by this much to press matrix > grid > film > lip
BUMP_CLR, BUMP_T, BUMP_PROUD = 0.3, 3.0, 1.0
PETG_RIM = 4.0                      # back_petg: rim height above the frame's back face
BOSS_D = 11.0
SCREW, HEAD_D, HEAD_T = 3.4, 7.6, 4.0   # M3x8 + 7 mm washer, recessed below the chest face
BAY = (-25.0, -75.0, 60.0, -30.0)   # x0,y0,x1,y1: posts instead of ribs so wires can run
PADS = (0.0, -45.0, 30.0, 14.0)     # matrix pigtail area (cx,cy,w,h): kept clear
EXIT_X, EXIT_W = 45.0, 12.0         # wire exit in bottom edge; mirror sign for the other side
TIE_Y, TIE_DX = -68.0, 7.5          # cable-tie strain relief

Z_IN, Z_OUT = -RIB_H, -RIB_H - PLATE


def box(x0, y0, z0, x1, y1, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def sq(s, z0, z1):
    return box(-s / 2, -s / 2, z0, s / 2, s / 2, z1)


def cyl(x, y, d, z0, z1):
    return Part.makeCylinder(d / 2, z1 - z0, V(x, y, z0))


def fuse(shapes):
    return shapes[0].multiFuse(shapes[1:]).removeSplitter()


def grid_short():
    z0, z1 = PCB, Z_GRID_TOP
    s = GRID_SQ
    shapes = [sq(s, z0, z1).cut(sq(s - 2 * GRID_WALL, z0, z1))]
    for k in range(1, 16):
        c, h, w = -80 + 10 * k, s / 2 - GRID_WALL / 2, GRID_WALL / 2
        shapes += [box(c - w, -h, z0, c + w, h, z1), box(-h, c - w, z0, h, c + w, z1)]
    return fuse(shapes)


def make_back(preload, rim_top):
    inner = OUTER + 2 * BUMP_CLR
    outer = inner + 2 * BUMP_T
    body = sq(outer, Z_OUT, rim_top)
    body = body.makeFillet(5.0, [e for e in body.Edges if abs(e.tangentAt(e.FirstParameter).z) > 0.99])
    body = body.makeChamfer(1.2, [e for e in body.Edges if abs(e.BoundBox.ZMin - Z_OUT) < 1e-6
                                  and abs(e.BoundBox.ZMax - Z_OUT) < 1e-6])
    body = body.cut(sq(inner, 0, rim_top + 1))          # frame sits here, on z = 0
    ring_in = POCKET + 2 * WALL_IN
    body = body.cut(sq(OUTER - 2 * WALL_OUT, Z_IN, 0).cut(sq(ring_in, Z_IN, 0)))
    body = body.cut(sq(POCKET, Z_IN, 0))
    # ribs under every second grid wall; posts in the wire bay
    ribs, h = [], POCKET / 2
    for c in range(-60, 61, 20):
        ribs += [box(c - RIB_T / 2, -h, Z_IN, c + RIB_T / 2, h, preload),
                 box(-h, c - RIB_T / 2, Z_IN, h, c + RIB_T / 2, preload)]
    bay = box(BAY[0], BAY[1], Z_IN, BAY[2], BAY[3], preload)
    lane = box(EXIT_X - 9, -h, Z_IN, EXIT_X + 9, BAY[1] + 1, preload)
    ribs = fuse(ribs).cut(bay).cut(lane)
    posts = []
    for x in range(-20, 60, 10):
        for y in range(-70, -30, 10):
            in_pads = abs(x - PADS[0]) < PADS[2] / 2 + 2 and abs(y - PADS[1]) < PADS[3] / 2 + 2
            in_lane = abs(x - EXIT_X) < 9 and y < -55
            if not (in_pads or in_lane):
                posts.append(cyl(x, y, 4.0, Z_IN, preload))
    bosses = [cyl(x, y, BOSS_D, Z_IN, 0) for x, y in BOSS]
    keep = sq(inner, Z_IN - 1, 1)
    solid = fuse([body, ribs.copy()] + posts + [b.common(keep) for b in bosses])
    tools = []
    for x, y in BOSS:
        tools += [cyl(x, y, SCREW, Z_OUT - 1, 1), cyl(x, y, HEAD_D, Z_OUT - 1, Z_OUT + HEAD_T)]
    tools.append(box(EXIT_X - EXIT_W / 2, -outer / 2 - 1, Z_IN, EXIT_X + EXIT_W / 2, -h + 1, 0))
    for s in (-1, 1):
        x = EXIT_X + s * TIE_DX
        tools.append(box(x - 1, TIE_Y - 2.5, Z_OUT - 1, x + 1, TIE_Y + 2.5, Z_IN + 1))
    tools.append(box(EXIT_X - TIE_DX - 1, TIE_Y - 2.5, Z_OUT - 1, EXIT_X + TIE_DX + 1, TIE_Y + 2.5, Z_OUT + 1.6))
    return solid.cut(fuse(tools)).removeSplitter()


frame = Part.read(os.path.join(HERE, "out", "front_shell.step"))
back, grid = make_back(PRELOAD, Z_FRONT + BUMP_PROUD), grid_short()
back_petg = make_back(0.0, PETG_RIM)
corner = back.common(box(48, 48, -50, 120, 120, 50)).removeSplitter()
matrix = sq(MAT, 0, PCB)
film = sq(160.2, Z_LIP - FILM, Z_LIP)
printed = dict(back_tpu=back, back_petg=back_petg, grid_short=grid, corner_test=corner)

report = []
for name, s in printed.items():
    m = Mesh.Mesh()
    m.addFacets(s.tessellate(0.05))
    m.write(os.path.join(OUT, name + ".stl"))
    s.exportStep(os.path.join(OUT, name + ".step"))
    bb = s.BoundBox
    report.append(f"{name:<12} valid={s.isValid()} solids={len(s.Solids)} mesh_solid={m.isSolid()} "
                  f"~{s.Volume / 1000 * (1.22 if name in ('back_tpu', 'corner_test') else 1.28):.0f} g solid "
                  f"bbox={bb.XLength:.1f}x{bb.YLength:.1f}x{bb.ZLength:.1f}")


def overlap(a, b, A, B, allow=0.01):
    v = A.common(B).Volume
    report.append(f"overlap {a} x {b}: {v:.3f} mm3 {'OK' if v <= allow else 'CLASH'}")


overlap("back", "frame", back, frame)
overlap("back_petg", "frame", back_petg, frame)
overlap("back_petg", "matrix", back_petg, matrix)
overlap("grid", "frame", grid, frame)
overlap("grid", "matrix", grid, matrix)
overlap("film", "grid", film, grid)
overlap("film", "frame", film, frame)
pre = back.common(sq(MAT, 0, PRELOAD)).Volume
v = back.common(matrix).Volume
report.append(f"preload back x matrix: {v:.1f} mm3, intended {pre:.1f} {'OK' if abs(v - pre) < 0.01 else 'CLASH'}")
for x, y in BOSS:   # each screw path must be clear through the back, and land on a frame hole
    pin = cyl(x, y, 3.0, Z_OUT - 1, 5)
    if pin.common(back).Volume > 0.01 or pin.common(back_petg).Volume > 0.01 or pin.common(frame).Volume > 0.01:
        report.append(f"screw at {x:.1f},{y:.1f} BLOCKED")
report.append(f"screw clamp thickness {RIB_H + PLATE - HEAD_T:.1f} mm; "
              f"overall {back.BoundBox.XLength:.1f} sq x {back.BoundBox.ZLength:.1f} deep")
txt = "\n".join(report)
open(os.path.join(OUT, "report.txt"), "w").write(txt + "\n")

doc = App.newDocument("pixelboard_wearable")
scene = dict(back_tpu=(back, (0.9, 0.45, 0.2)), back_petg=(back_petg, (0.35, 0.45, 0.6)), grid_short=(grid, (0.85, 0.85, 0.85)),
             front_frame=(frame, (0.25, 0.25, 0.28)), matrix=(matrix, (0.1, 0.4, 0.15)),
             film=(film, (0.8, 0.9, 1.0)))
for n, (s, _) in scene.items():
    doc.addObject("Part::Feature", n).Shape = s
doc.recompute()
if App.GuiUp:
    import FreeCADGui as Gui
    for o in doc.Objects:
        o.ViewObject.Visibility = True
        o.ViewObject.ShapeColor = scene[o.Name][1]
    view = Gui.activeDocument().activeView()
    view.setAnimationEnabled(False)

    def shot(fname, visible, rot, shift=None):
        for o in doc.Objects:
            o.ViewObject.Visibility = o.Name in visible
            o.Placement.Base = V(0, 0, (shift or {}).get(o.Name, 0))
        view.setCameraOrientation(App.Rotation(*rot))
        Gui.updateGui()
        view.fitAll()
        view.saveImage(os.path.join(OUT, fname), 1200, 900, "White")

    shot("preview_inside.png", ["back_tpu"], (0, 0, 0))
    shot("preview_chest.png", ["back_tpu"], (V(0, 1, 0), 155))
    shot("preview_petg.png", ["back_petg"], (V(1, 0.6, 0.2), 50))
    shot("preview_exploded.png", [n for n in scene if n != "back_petg"], (V(1, 0.6, 0.2), 60),
         dict(matrix=30, grid_short=55, film=80, front_frame=100))
    for o in doc.Objects:
        o.ViewObject.Visibility = o.Name != "back_petg"   # same place as back_tpu; toggle in the tree
        o.Placement.Base = V(0, 0, 0)
    view.viewIsometric()
    view.fitAll()
doc.saveAs(os.path.join(OUT, "pixelboard_wearable.FCStd"))
if App.GuiUp and sys.argv[-1].endswith("wearable.py"):
    os._exit(0)
