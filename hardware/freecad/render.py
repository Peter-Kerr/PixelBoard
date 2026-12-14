"""Render preview PNGs of the case STLs (run with FreeCAD's bundled python: has matplotlib).

    "C:/Program Files/FreeCAD 1.1/bin/python.exe" hardware/freecad/render.py
"""
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")


def load_stl(path):
    with open(path, "rb") as f:
        data = f.read()
    n = int.from_bytes(data[80:84], "little")
    rec = np.frombuffer(data[84:84 + n * 50], dtype=np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")]))
    return rec["v"].reshape(-1, 3, 3).astype(float)


COLORS = dict(front_shell=(0.25, 0.25, 0.28), grid=(0.85, 0.85, 0.85),
              diffuser=(0.97, 0.97, 1.0), back_shell=(0.35, 0.45, 0.6),
              pod_lid=(0.45, 0.6, 0.75))


def shade(tris, base, light=np.array([0.4, -0.5, 0.8])):
    nrm = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-12
    k = 0.35 + 0.65 * np.clip(np.abs(nrm @ (light / np.linalg.norm(light))), 0, 1)
    return np.clip(np.outer(k, base), 0, 1)


def render(fname, offsets, elev, azim, title, alpha=None):
    fig = plt.figure(figsize=(10, 8), dpi=110)
    ax = fig.add_subplot(projection="3d")
    allv = []
    for name, dz in offsets.items():
        t = load_stl(os.path.join(OUT, f"{name}.stl")).copy()
        t[:, :, 2] += dz
        # plot coords: x, z(depth) -> y axis, y(up) -> z axis
        tp = t[:, :, [0, 2, 1]]
        pc = Poly3DCollection(tp, facecolors=shade(tp, COLORS[name]), edgecolors="none",
                              alpha=(alpha or {}).get(name, 1.0))
        ax.add_collection3d(pc)
        allv.append(tp.reshape(-1, 3))
    v = np.vstack(allv)
    c, r = (v.max(0) + v.min(0)) / 2, (v.max(0) - v.min(0)).max() / 2
    for setl, i in ((ax.set_xlim, 0), (ax.set_ylim, 1), (ax.set_zlim, 2)):
        setl(c[i] - r, c[i] + r)
    ax.set_box_aspect((1, 1, 1))
    ax.view_init(elev=elev, azim=azim)
    ax.set_axis_off()
    ax.set_title(title)
    fig.savefig(os.path.join(OUT, fname), bbox_inches="tight")
    plt.close(fig)
    print("wrote", fname)


render("preview_exploded.png",
       dict(pod_lid=-70, back_shell=-40, grid=25, diffuser=50, front_shell=75), 18, -60,
       "PixelBoard case - exploded (back shell, grid, diffuser, front shell)",
       alpha=dict(diffuser=0.6))
render("preview_back.png", dict(pod_lid=-25, back_shell=0, front_shell=0), 15, -40,
       "Rear - pod open for board access, lid pulled back")
