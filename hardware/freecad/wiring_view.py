"""Labelled wiring views of the wearable matrix case (reference only, nothing here is printed).

Run wearable.py first, then:
    "C:/Program Files/FreeCAD 1.1/bin/freecad.exe" hardware/freecad/wiring_view.py
Writes out_wearable/wiring_exploded.png and wiring_route.png. Connector is a GX12-size placeholder.
"""
import os
import re
import sys
import traceback
import FreeCAD as App
import FreeCADGui as Gui
import Part

V = App.Vector
HERE = os.path.dirname(os.path.abspath(sys.argv[-1]))
OUT = os.path.join(HERE, "out_wearable")
WIRE_D, WZ = 2.2, -3.8
W, H = 1600, 1200
# name: (colour, start on matrix, route in plan view to the exit). Pad positions are assumed.
WIRES = {
    "v5": ((0.85, 0.1, 0.1), [(12, -43.8), (46.2, -43.8), (46.2, -56), (48.6, -62), (48.6, -98)]),
    "gnd": ((0.08, 0.08, 0.08), [(6, -46.2), (43.8, -46.2), (43.8, -56), (46.2, -62), (46.2, -98)]),
    "data": ((0.1, 0.65, 0.2), [(0, -45), (0, -53.8), (41.4, -53.8), (43.8, -62), (43.8, -98)]),
    "gnd2": ((0.5, 0.5, 0.5), [(-6, -45), (-6, -56.2), (39, -56.2), (41.4, -62), (41.4, -98)]),
}
CX = 45.0


def tube(pts, d):
    shapes = []
    for a, b in zip(pts, pts[1:]):
        shapes += [Part.makeCylinder(d / 2, (b - a).Length, a, b - a), Part.makeSphere(d / 2, b)]
    return shapes[0].multiFuse(shapes[1:])


def ycyl(d, y0, y1):
    return Part.makeCylinder(d / 2, y0 - y1, V(CX, y0, WZ), V(0, -1, 0))


def box(x0, y0, z0, x1, y1, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def wiring(lift):
    s = {}
    for n, (col, pts) in WIRES.items():
        p3 = [V(*pts[0], lift)] + [V(x, y, WZ) for x, y in pts] + [V(CX + (pts[-1][0] - CX) * 0.4, -108, WZ)]
        s[n] = (tube(p3, WIRE_D), col)
    tie = box(37.0, -69.5, -8.0, 53.0, -66.5, -2.0).cut(box(38.0, -70, -6.5, 52.0, -66, -2.6))
    s["tie"] = (tie, (0.95, 0.95, 0.9))
    s["sleeve"] = (ycyl(8, -106, -126), (0.15, 0.15, 0.15))
    metal = (0.72, 0.74, 0.78)
    s["plug"] = (ycyl(12, -124, -146).fuse(ycyl(15, -134, -143)), metal)
    s["socket"] = (ycyl(13, -164, -186).fuse(ycyl(9, -158, -164)), metal)
    s["cable"] = (ycyl(8, -186, -225), (0.15, 0.15, 0.15))
    return s


def step(folder, name):
    return Part.read(os.path.join(HERE, folder, name + ".step"))


def render(fname, scene, n, up, labels, title):
    doc = App.newDocument("wiring")
    for name, (shp, col, dz) in scene.items():
        o = doc.addObject("Part::Feature", name)
        o.Shape = shp
        o.Placement.Base = V(0, 0, dz)
        o.ViewObject.ShapeColor = col
        o.ViewObject.LineWidth = 1
    doc.recompute()
    view = Gui.activeDocument().activeView()
    view.setAnimationEnabled(False)
    view.setCameraType("Orthographic")
    n = V(*n).normalize()
    rot = App.Rotation(V(*up).cross(n), V(), n, "ZXY")
    view.setCameraOrientation(rot)
    Gui.updateGui()
    view.fitAll()
    cam = view.getCamera()   # Open Inventor text
    h = float(re.search(r"\bheight\s+(\S+)", cam).group(1)) * 1.12
    view.setCamera(re.sub(r"\bheight\s+\S+", f"height {h}", cam))
    c = V(*map(float, re.search(r"\bposition\s+(\S+)\s+(\S+)\s+(\S+)", cam).groups()))
    raw = os.path.join(OUT, fname)
    view.saveImage(raw, W, H, "White")

    def px(p):
        q = rot.inverted().multVec(V(*p) - c)
        return W / 2 + q.x / h * H, H / 2 - q.y / h * H

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    img = plt.imread(raw)
    fig = plt.figure(figsize=(W / 100, H / 100), dpi=100)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.imshow(img, extent=(0, W, H, 0))
    ax.set_xlim(0, W)
    ax.set_ylim(H, 0)
    ax.axis("off")
    ax.text(W / 2, 35, title, ha="center", va="center", fontsize=20, weight="bold")
    for text, p, side, ty in labels:
        x = 25 if side == "l" else W - 25
        ax.annotate(text, xy=px(p), xytext=(x, ty), ha="left" if side == "l" else "right", va="center",
                    fontsize=14, arrowprops=dict(arrowstyle="-|>", color="#c03000", lw=1.3),
                    bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="#888"))
    fig.savefig(raw)
    plt.close(fig)
    App.closeDocument(doc.Name)


def main():
    back, grid, frame = step("out_wearable", "back_petg"), step("out_wearable", "grid_short"), step("out", "front_shell")
    matrix, film = box(-80, -80, 0, 80, 80, 0.5), box(-80, -80, 11.22, 80, 80, 11.3)
    for n, (s, _) in wiring(0).items():
        v = s.common(back).Volume
        print(f"{n}: overlap with back {v:.2f} mm3")
    blue, green = (0.35, 0.45, 0.6), (0.1, 0.4, 0.15)
    zm, zg, zf, zs = 75, 115, 150, 175
    scene = dict(back=(back, blue, 0), matrix=(matrix, green, zm), grid=(grid, (0.85, 0.85, 0.85), zg),
                 film=(film, (0.75, 0.88, 1.0), zf), frame=(frame, (0.25, 0.25, 0.28), zs))
    scene.update({k: (s, c, 0) for k, (s, c) in wiring(zm).items()})
    render("wiring_exploded.png", scene, (-0.45, -0.8, 0.5), (0, 0, 1), [
        ("Front frame (printed)", (-90, 20, zs + 6), "l", 200),
        ("Diffuser film, 0.08 mm", (-80, -60, zf + 11), "l", 340),
        ("Short grid", (-80, -50, zg + 5), "l", 480),
        ("LED matrix", (-80, -40, zm), "l", 620),
        ("Back (PETG test / TPU)", (-93, -30, -4), "l", 800),
        ("Wires from back of matrix", (12, -43.8, 35), "r", 640),
        ("Wire exit slot", (51, -93, -2.5), "r", 800),
        ("Locking 4-pin plug\n(on a short tail)", (45, -138, WZ), "r", 960),
        ("Mating half + cable\nto belt pack", (45, -200, WZ), "r", 1100),
    ], "Matrix case: exploded, with wiring")
    scene = dict(back=(back, blue, 0))
    scene.update({k: (s, c, 0) for k, (s, c) in wiring(0).items()})
    render("wiring_route.png", scene, (0, 0, 1), (0, 1, 0), [
        ("+5V (red)", (30, -43.8, 0), "r", 480),
        ("GND (black)", (36, -46.2, 0), "r", 560),
        ("DATA (green)", (25, -53.8, 0), "l", 560),
        ("2nd GND (grey),\ntwisted with DATA in the cable", (15, -56.2, 0), "l", 680),
        ("Cable tie", (52.5, -68, 0), "r", 660),
        ("Wire exit slot", (51, -92, 0), "r", 760),
        ("Locking 4-pin plug", (52, -138, 0), "r", 880),
        ("Mating half + cable\nto belt pack", (49, -200, 0), "r", 1060),
    ], "Wire route inside the back (seen from the front, matrix removed)")


try:
    main()
except Exception:
    traceback.print_exc()
    open(os.path.join(OUT, "wiring_error.txt"), "w").write(traceback.format_exc())
sys.stdout.flush()
os._exit(0)
