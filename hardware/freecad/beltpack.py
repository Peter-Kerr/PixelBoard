"""PixelBoard belt pack: Anker Prime 20K (A110B) + ESP32 protoboard. Parametric FreeCAD script.

Run:  "C:/Program Files/FreeCAD 1.1/bin/freecad.exe" hardware/freecad/beltpack.py
Outputs in out_beltpack/: tray and lid (PETG-HF, no supports), FCStd, report.txt, labelled views.

Coordinates (mm), seen from behind the wearer: X right (wearer's right), Y up, Z away from the body.
z = 0 is the face against the body. Origin = inside bottom-left corner of the box.
Lower bay: bank on its side, display outward, ports right, button down. Upper: board left, cable slack right.
"""
import os
import sys
import traceback
import FreeCAD as App
import FreeCADGui as Gui
import Part
import Mesh

V = App.Vector
HERE = os.path.dirname(os.path.abspath(sys.argv[-1]))
OUT = os.path.join(HERE, "out_beltpack")
os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, HERE)
from fcview import render  # noqa: E402

# ---- power bank. Overall sizes: Anker. Which side is 50/44, button and port spots: judged from photos. MEASURE.
BANK_L, BANK_W, BANK_D = 147.0, 50.0, 44.0      # length, display-face width, depth
BANK_CLR = 0.75                                 # per side; pad with thin foam if it rattles
BUTTON_FROM_PORTS, BUTTON_HOLE = 36.0, (30.0, 22.0)
PLUG_SPACE = 44.0                               # USB-C plug + cable bend beyond the ports
# ---- electronics, as in case.py
PB_W, PB_H, PB_T = 90.0, 70.0, 1.6
PB_DX, PB_DY = 83.0, 63.0                       # board mount holes
ST_H, ST_D, ST_HOLE = 5.0, 6.0, 2.2             # standoffs, M2.5 self-tap
JACK_D, ROCKER = 8.2, (19.2, 12.9)              # panel jack, KCD1 cutout
CABLE_D = 9.0                                   # cable to the matrix case
# ---- box
WALL, FLOOR, LID, DIV = 2.4, 3.0, 2.4, 2.0
RAIL = 1.0                                      # air gap under the bank
WING, BELT_SLOT, BELT_T = 19.0, (6.0, 44.0), 5.0    # belts up to 40 mm wide, wing thickness
INS_D, INS_DEPTH, BOSS_D, SCREW = 4.5, 6.0, 8.5, 3.4    # workshop: parts/heat-insert-m3.md

BANK_X = BANK_CLR
XI = BANK_X + BANK_L + PLUG_SPACE
Y_DIV = BANK_W + 2 * BANK_CLR
Y_UP = Y_DIV + DIV
YI = Y_UP + PB_H + 3.5
BANK_Z = FLOOR + RAIL
Z_TOP = BANK_Z + BANK_D + 0.5
X_PART = PB_W + 5.0
PORT_X = BANK_X + BANK_L
BX, BY = X_PART / 2, Y_UP + (YI - Y_UP) / 2     # board centre
Z_HI = 36.0                                     # jack and cable height: above the board's parts
OX0, OX1, OY0, OY1 = -WALL, XI + WALL, -WALL, YI + WALL
EAR = BOSS_D / 2 - 1.0
BOSS = [(OX0 - EAR, OY0 + BOSS_D / 2), (OX0 - EAR, OY1 - BOSS_D / 2),
        (OX1 + EAR, OY0 + BOSS_D / 2), (OX1 + EAR, OY1 - BOSS_D / 2),
        (X_PART + WALL + EAR, YI - EAR), (X_PART + WALL + EAR, Y_UP + EAR)]
JACK_Y, ROCKER_Y, ROCKER_Z = BY, BY + 5, 30.0
CABLE_Y = YI - 14.0
SLOT_Y = OY0 + (OY1 - OY0) * 0.56               # belt slightly above the middle so the pack hangs upright


def box(x0, y0, z0, x1, y1, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def cyl(x, y, d, z0, z1):
    return Part.makeCylinder(d / 2, z1 - z0, V(x, y, z0))


def xcyl(y, z, d, x0, x1):
    return Part.makeCylinder(d / 2, x1 - x0, V(x0, y, z), V(1, 0, 0))


def rbox(x0, y0, z0, x1, y1, z1, r):
    b = box(x0, y0, z0, x1, y1, z1)
    return b.makeFillet(r, [e for e in b.Edges if e.BoundBox.ZLength > (z1 - z0) - 1e-6])


def fuse(shapes):
    return shapes[0].multiFuse(shapes[1:]).removeSplitter()


def tray():
    body = [rbox(OX0, OY0, 0, OX1, OY1, Z_TOP, 3.0),
            rbox(OX0 - WING, OY0, 0, OX1 + WING, OY1, FLOOR, 6.0),
            rbox(OX0 - WING, SLOT_Y - 32, 0, OX1 + WING, SLOT_Y + 32, BELT_T, 6.0)]
    hollow = box(0, 0, FLOOR, XI, YI, Z_TOP + 1)
    keep = [box(-1, Y_DIV, 0, PORT_X + 3.5, Y_UP, Z_TOP),                    # bank / board divider
            box(X_PART, Y_DIV, 0, X_PART + WALL, YI + 1, Z_TOP),             # board / cable partition
            box(PORT_X + 0.5, Y_DIV - 8, 0, PORT_X + 3.5, Y_DIV + 1, Z_TOP),  # stops either side of the ports
            box(PORT_X + 0.5, -1, 0, PORT_X + 3.5, 8, Z_TOP)]
    keep += [box(x, 6, 0, x + 3, Y_DIV - 6, BANK_Z) for x in (15, 55, 95, 132)]
    keep += [cyl(BX + sx * PB_DX / 2, BY + sy * PB_DY / 2, ST_D, 0, FLOOR + ST_H) for sx in (-1, 1) for sy in (-1, 1)]
    keep += [cyl(x, y, BOSS_D, 0, Z_TOP) for x, y in BOSS]
    t = fuse([fuse(body).cut(hollow)] + keep)
    tools = [cyl(x, y, INS_D, Z_TOP - INS_DEPTH, Z_TOP + 1) for x, y in BOSS]
    tools += [cyl(BX + sx * PB_DX / 2, BY + sy * PB_DY / 2, ST_HOLE, 1.0, 20) for sx in (-1, 1) for sy in (-1, 1)]
    for s, x in ((-1, OX0 - WING / 2 - 1), (1, OX1 + WING / 2 + 1)):
        tools.append(rbox(x - BELT_SLOT[0] / 2, SLOT_Y - BELT_SLOT[1] / 2, -1,
                          x + BELT_SLOT[0] / 2, SLOT_Y + BELT_SLOT[1] / 2, 10, 2.0))
    bx, bz = PORT_X - BUTTON_FROM_PORTS, BANK_Z + BANK_D / 2
    tools.append(box(bx - BUTTON_HOLE[0] / 2, OY0 - 1, bz - BUTTON_HOLE[1] / 2, bx + BUTTON_HOLE[0] / 2, 0.01, bz + BUTTON_HOLE[1] / 2))
    tools.append(xcyl(JACK_Y, Z_HI, JACK_D, X_PART - 1, X_PART + WALL + 1))
    tools.append(box(X_PART - 1, YI - 24, FLOOR + 12, X_PART + WALL + 1, YI - 14, FLOOR + 20))   # switch wires
    tools.append(box(XI - 1, ROCKER_Y - ROCKER[0] / 2, ROCKER_Z - ROCKER[1] / 2, OX1 + 1, ROCKER_Y + ROCKER[0] / 2, ROCKER_Z + ROCKER[1] / 2))
    tools.append(xcyl(CABLE_Y, Z_HI, CABLE_D, OX0 - 1, 1))
    return t.cut(fuse(tools)).removeSplitter()


def lid():
    plate = [rbox(OX0, OY0, Z_TOP, OX1, OY1, Z_TOP + LID, 3.0)]
    plate += [cyl(x, y, BOSS_D, Z_TOP, Z_TOP + LID) for x, y in BOSS]
    # locating ribs just inside the long walls, clear of the bank and bosses
    plate.append(box(PORT_X + 8, 0.3, Z_TOP - 3, XI - 3, 2.3, Z_TOP + 1))
    plate.append(box(8, YI - 2.3, Z_TOP - 3, X_PART - 8, YI - 0.3, Z_TOP + 1))
    tools = [cyl(x, y, SCREW, Z_TOP - 5, Z_TOP + 10) for x, y in BOSS]
    tools.append(rbox(BANK_X + 12, 7, Z_TOP - 5, PORT_X - 10, Y_DIV - 7, Z_TOP + 10, 8.0))      # display + cooling
    for i in range(6):
        y = BY - 20 + i * 8
        tools.append(box(BX - 30, y - 1.5, Z_TOP - 5, BX + 30, y + 1.5, Z_TOP + 10))
    return fuse(plate).cut(fuse(tools)).removeSplitter()


def dummies():
    zb = FLOOR + ST_H
    bank = box(BANK_X, BANK_CLR, BANK_Z, PORT_X, BANK_CLR + BANK_W, BANK_Z + BANK_D)
    bank = bank.makeFillet(7, [e for e in bank.Edges if e.BoundBox.XLength > 100])
    cy, cz = BANK_CLR + 15, BANK_Z + BANK_D / 2                 # a USB-C port
    plug = box(PORT_X, cy - 6, cz - 3.5, PORT_X + 30, cy + 6, cz + 3.5)
    comps = fuse([box(BX - 26, BY - 30, zb + PB_T, BX + 26, BY - 1, zb + PB_T + 14),
                  box(BX - 13, BY + 5, zb + PB_T, BX + 13, BY + 13, zb + PB_T + 9),
                  cyl(BX - 5, BY + 26, 10, zb + PB_T, zb + PB_T + 20)])
    coil = Part.makeTorus(20, 5, V(X_PART + 43, BY, 13))
    rk = box(XI - 25, ROCKER_Y - 9.4, ROCKER_Z - 6.3, OX1, ROCKER_Y + 9.4, ROCKER_Z + 6.3).fuse(
        box(OX1, ROCKER_Y - 10.5, ROCKER_Z - 7.5, OX1 + 3, ROCKER_Y + 10.5, ROCKER_Z + 7.5))
    return dict(
        bank=(bank, (0.45, 0.47, 0.5)),
        board=(box(BX - PB_W / 2, BY - PB_H / 2, zb, BX + PB_W / 2, BY + PB_H / 2, zb + PB_T), (0.75, 0.6, 0.3)),
        components=(comps, (0.15, 0.2, 0.55)),
        usb_plug=(plug, (0.1, 0.1, 0.1)),
        jack=(xcyl(JACK_Y, Z_HI, 8, X_PART - 14, X_PART + WALL + 3).fuse(xcyl(JACK_Y, Z_HI, 11, X_PART - 10, X_PART)), (0.7, 0.7, 0.72)),
        barrel_plug=(xcyl(JACK_Y, Z_HI, 10, X_PART + WALL + 3, X_PART + WALL + 32), (0.1, 0.1, 0.1)),
        cable_coil=(coil, (0.12, 0.12, 0.12)),
        rocker=(rk, (0.7, 0.1, 0.1)),
        matrix_cable=(xcyl(CABLE_Y, Z_HI, 8, OX0 - 45, 14), (0.12, 0.12, 0.12)))


def main():
    t, l, d = tray(), lid(), dummies()
    rep = []
    for name, s in (("tray", t), ("lid", l)):
        p = s.copy()
        if name == "lid":       # export in print orientation, outside face down
            p.rotate(V(0, 0, 0), V(1, 0, 0), 180)
        p.translate(V(0, 0, -p.BoundBox.ZMin))
        m = Mesh.Mesh()
        m.addFacets(p.tessellate(0.05))
        m.write(os.path.join(OUT, name + ".stl"))
        p.exportStep(os.path.join(OUT, name + ".step"))
        b = p.BoundBox
        rep.append(f"{name}: valid={s.isValid()} solids={len(s.Solids)} mesh_solid={m.isSolid()} ~{s.Volume / 1000 * 1.28:.0f} g solid "
                   f"bbox={b.XLength:.1f}x{b.YLength:.1f}x{b.ZLength:.1f} bed={'OK' if max(b.XLength, b.YLength) <= 250 else 'TOO BIG'}")

    def check(a, b, A, B):
        v = A.common(B).Volume
        rep.append(f"overlap {a} x {b}: {v:.2f} {'OK' if v < 0.01 else 'CLASH'}")
    check("tray", "lid", t, l)
    for n, (s, _) in d.items():
        check("tray", n, t, s)
        check("lid", n, l, s)
    names = list(d)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            v = d[a][0].common(d[b][0]).Volume
            if v > 0.01:
                rep.append(f"overlap {a} x {b}: {v:.2f} CLASH")
    # assembly: bank (plug fitted) and board must lift straight out through the open face
    for n in ("bank", "usb_plug", "board"):
        b = d[n][0].BoundBox
        up = box(b.XMin, b.YMin, b.ZMin, b.XMax, b.YMax, Z_TOP + 60) if n != "bank" else \
            fuse([d[n][0], box(b.XMin, b.YMin, b.ZMin + 7, b.XMax, b.YMax, Z_TOP + 60)])
        v = up.common(t).Volume
        rep.append(f"insertion path {n}: {v:.2f} {'OK' if v < 0.01 else 'BLOCKED'}")
    for x, y in BOSS:
        if cyl(x, y, 3, Z_TOP - 5.9, Z_TOP + 9).common(t.fuse(l)).Volume > 0.01:
            rep.append(f"screw {x:.0f},{y:.0f} BLOCKED")
    b = l.fuse(t).BoundBox
    rep.append(f"assembled {b.XLength:.1f} x {b.YLength:.1f} x {b.ZLength:.1f} (box without wings {OX1 - OX0:.1f} wide)")
    open(os.path.join(OUT, "report.txt"), "w").write("\n".join(rep) + "\n")
    print("\n".join(rep))

    doc = App.newDocument("pixelboard_beltpack")
    blue, orange = (0.35, 0.45, 0.6), (0.55, 0.65, 0.8)
    for n, (s, c) in {**d, "tray": (t, blue), "lid": (l, orange)}.items():
        o = doc.addObject("Part::Feature", n)
        o.Shape = s
        o.ViewObject.ShapeColor = c
        o.ViewObject.Visibility = True
    doc.recompute()
    Gui.activeDocument().activeView().viewIsometric()
    Gui.SendMsgToActiveView("ViewFit")
    doc.saveAs(os.path.join(OUT, "pixelboard_beltpack.FCStd"))

    base = {"tray": (t, blue, 0), **{n: (s, c, 0) for n, (s, c) in d.items()}}
    zc = BANK_Z + BANK_D
    render(os.path.join(OUT, "layout.png"), base, (0, 0, 1), (0, 1, 0), [
        ("Cable to matrix case", (OX0 - 30, CABLE_Y, Z_HI), "l", 200),
        ("ESP32 board", (12, BY - 5, 10), "l", 430),
        ("Belt slot", (OX0 - WING / 2 - 1, SLOT_Y - 12, 5), "l", 620),
        ("Anker Prime 20K\n(display faces out)", (25, 25, zc), "l", 830),
        ("Switch", (OX1 + 2, ROCKER_Y + 6, 30), "r", 250),
        ("Barrel jack + plug", (X_PART + 25, JACK_Y + 3, Z_HI), "r", 130),
        ("Room for cable slack", (X_PART + 62, BY - 12, 13), "r", 480),
        ("USB-C plug", (PORT_X + 25, BANK_CLR + 15, 26), "r", 700),
        ("Button hole (underside)", (PORT_X - BUTTON_FROM_PORTS, OY0, 26), "r", 1000),
    ], "Belt pack, lid off (seen from behind you)")
    ex = {**base, "lid": (l, orange, 70)}
    render(os.path.join(OUT, "exploded.png"), ex, (-0.35, -0.75, 0.75), (0, 0.7, 0.7), [], "Belt pack, exploded")
    closed = {**base, "lid": (l, orange, 0)}
    render(os.path.join(OUT, "closed.png"), closed, (0.45, -0.6, 0.75), (0, 1, 0), [], "Belt pack, closed (from below right)")


try:
    main()
except Exception:
    print(traceback.format_exc())
sys.stdout.flush()
os._exit(0)
