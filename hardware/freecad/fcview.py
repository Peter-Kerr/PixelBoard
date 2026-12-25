"""Labelled orthographic renders from FreeCAD (GUI mode). Shared by wiring_view.py and beltpack.py."""
import re
import FreeCAD as App
import FreeCADGui as Gui

V = App.Vector
W, H = 1600, 1200


def render(path, scene, n, up, labels, title):
    doc = App.newDocument("wiring")
    for name, (shp, col, dz, *tr) in scene.items():
        o = doc.addObject("Part::Feature", name)
        o.Shape = shp
        o.Placement.Base = V(0, 0, dz)
        o.ViewObject.ShapeColor = col
        o.ViewObject.LineWidth = 1
        o.ViewObject.Transparency = tr[0] if tr else 0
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
    raw = path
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
