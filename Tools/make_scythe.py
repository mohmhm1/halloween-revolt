"""Models the hero's scythe (after the title art) and writes Art/Generated/scythe.obj. Z runs up the handle, the blade sweeps along +Y."""
import math
import os
import numpy as np

here = os.path.dirname(os.path.abspath(__file__))
V, UV, F = [], [], {"Wood": [], "Collar": [], "Blade": [], "Edge": []}

def tube(path, radii, part, sides=20):
    base = len(V)
    path = np.array(path, float)
    for i, p in enumerate(path):
        t = path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]
        t /= np.linalg.norm(t)
        a = np.cross(t, [1, 0, 0]); a /= np.linalg.norm(a)
        b = np.cross(t, a)
        for s in range(sides + 1):
            q = 2 * math.pi * s / sides
            knob = 1 + (0.05 * math.sin(3 * q + i * 0.31) + 0.06 * math.sin(2 * q + i * 0.17 + 1) + 0.05 * math.sin(i * 0.73) if part == "Wood" else 0)
            V.append(p + (a * math.cos(q) + b * math.sin(q)) * radii[i] * knob); UV.append((s / sides, i * (0.125 if part == "Wood" else 0.25)))
    n = sides + 1
    for i in range(len(path) - 1):
        for s in range(sides):
            a, b, c, d = base + i * n + s, base + i * n + s + 1, base + (i + 1) * n + s + 1, base + (i + 1) * n + s
            F[part] += [(a, b, c), (a, c, d)]
    for end, flip in ((0, True), (len(path) - 1, False)):
        V.append(path[end]); UV.append((0.5, 0.5)); m = len(V) - 1
        for s in range(sides):
            a, b = base + end * n + s, base + end * n + s + 1
            F[part].append((m, b, a) if flip else (m, a, b))

zs = np.linspace(-85, 80, 49)
bend = lambda z: 7 * math.sin((z + 85) / 165 * math.pi * 1.5)
tube([(0, bend(z), z) for z in zs], [1.85 + 0.45 * abs(z) / 85 for z in zs], "Wood")
top = bend(80)
tube([(0, bend(z), z) for z in (66, 68, 82, 84)], [2.9, 3.6, 3.6, 2.9], "Collar")

# Crescent blade: spine and cutting edge are two arcs that meet at the tip
steps = 26
rows = []
for i in range(steps + 1):
    t = i / steps
    spine = np.array([0, top + 2 + 88 * t, 78 + 16 * math.sin(t * math.pi * 0.62) - 40 * t ** 2.1])
    width = 17 * (1 - t) ** 0.62 * (0.72 + 0.28 * math.sin(min(t * 6, math.pi / 2)))
    d = np.array([0, -0.25 - 0.25 * t, -1.0]); d /= np.linalg.norm(d)
    thick = 0.95 * (1 - 0.75 * t)
    rows.append((spine, spine + d * width * 0.72, spine + d * width, thick))
base = len(V)
for i, (s, m, e, th) in enumerate(rows):
    for x, p, v in ((th, s, 0), (th * 0.8, m, 0.7), (0, e, 1), (-th * 0.8, m, 0.7), (-th, s, 0)):
        V.append(p + np.array([x, 0, 0])); UV.append((i / steps, v))
for i in range(steps):
    for k, part in ((0, "Blade"), (1, "Edge"), (2, "Edge"), (3, "Blade"), (4, "Blade")):
        k2 = (k + 1) % 5
        a, b, c, d = base + i * 5 + k, base + i * 5 + k2, base + (i + 1) * 5 + k2, base + (i + 1) * 5 + k
        F[part] += [(a, c, b), (a, d, c)]
F["Blade"] += [(base, base + 1, base + 3), (base, base + 3, base + 4), (base + 1, base + 2, base + 3)]

with open(os.path.join(here, "../Art/Generated/scythe.obj"), "w") as f:
    f.write("o scythe\n")
    f.writelines("v %.4f %.4f %.4f\n" % tuple(v) for v in V)
    f.writelines("vt %.4f %.4f\n" % uv for uv in UV)
    for part, tris in F.items():
        f.write("usemtl %s\n" % part)
        f.writelines("f " + " ".join("%d/%d" % (i + 1, i + 1) for i in t) + "\n" for t in tris)
print("scythe:", len(V), "points")
