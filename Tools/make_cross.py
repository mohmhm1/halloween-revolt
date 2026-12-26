"""Draws the wooden post the scarecrow hangs from in the trailer: Art/Generated/cross.obj. Then Tools/film_setup.py imports it.
Units are cm, Z up. Texture dots are laid at one repeat per 2 metres, along the grain."""
import os
import numpy as np
rng = np.random.default_rng(5)
V, U, F = [], [], {"Wood": [], "Rope": []}

def beam(a, b, wide, thick, parts=26, rough=.5):
    """A hewn beam from a to b: slightly crooked, with worn edges"""
    a, b = np.array(a, float), np.array(b, float); way = (b - a) / np.linalg.norm(b - a); long = np.linalg.norm(b - a)
    side = np.array([0, 1, 0.]) if abs(way[1]) < .9 else np.array([1, 0, 0.]); up = np.cross(way, side); side = np.cross(up, way)
    ring = [(1, .72), (.72, 1), (-.72, 1), (-1, .72), (-1, -.72), (-.72, -1), (.72, -1), (1, -.72)]
    n = len(ring); first = len(V); walk = np.cumsum(rng.normal(0, .25, (parts + 1, 2)), 0); walk -= np.linspace(0, 1, parts + 1)[:, None] * walk[-1]
    around = np.concatenate([[0], np.cumsum([np.hypot(*(np.subtract(ring[(k + 1) % n], ring[k]) * (wide, thick) / 2)) for k in range(n)])])
    for i in range(parts + 1):
        c = a + way * long * i / parts + side * walk[i, 0] + up * walk[i, 1]
        for k in range(n + 1):
            r = ring[k % n]; seed = np.random.default_rng(i * 97 + (k % n) * 13 + first).normal(0, rough, 2)
            V.append(c + side * (r[0] * wide / 2 + seed[0]) + up * (r[1] * thick / 2 + seed[1])); U.append((around[k] / 200, long * i / parts / 200))
    for i in range(parts):
        for k in range(n):
            p = first + i * (n + 1) + k; q = p + n + 1; F["Wood"] += [(p, p + 1, q + 1), (p, q + 1, q)]
    for row, flip in ((0, 1), (parts, 0)):
        s = first + row * (n + 1); m = len(V); V.append(np.mean(V[s:s + n], 0)); U.append((.5, .5))
        for k in range(n): F["Wood"].append((m, s + k + 1, s + k) if flip else (m, s + k, s + k + 1))

def rope(centre, axis, wide, thick, turns, pitch=2.3, fat=1.15):
    """Rope wound round a beam"""
    axis = np.array(axis, float); s = np.array([0, 1, 0.]) if abs(axis[1]) < .9 else np.array([1, 0, 0.]); u = np.cross(axis, s); s = np.cross(u, axis)
    steps = int(turns * 28); path = []
    for i in range(steps + 1):
        t = 2 * np.pi * i / 28; e = .45
        path.append(np.array(centre) + axis * pitch * (i / 28 - turns / 2) + s * np.sign(np.cos(t)) * abs(np.cos(t)) ** e * (wide / 2 + fat * .7) + u * np.sign(np.sin(t)) * abs(np.sin(t)) ** e * (thick / 2 + fat * .7))
    first = len(V)
    for i, p in enumerate(path):
        d = path[min(i + 1, steps)] - path[max(i - 1, 0)]; d /= np.linalg.norm(d); x = np.cross(d, axis); x /= np.linalg.norm(x); y = np.cross(d, x)
        for k in range(7): w = 2 * np.pi * k / 6 + i * .55; V.append(p + fat * (np.cos(w) * x + np.sin(w) * y) * (1 + .12 * (k % 2))); U.append((k / 6 * .1, i / 28 * .4))
    for i in range(steps):
        for k in range(6): p = first + i * 7 + k; q = p + 7; F["Rope"] += [(p, p + 1, q + 1), (p, q + 1, q)]

# A farmer's scarecrow frame: it ends at his neck, and the bar has slipped
beam((0, 3, -60), (0, 0, 193), 13, 12)
beam((9, -92, 194), (9, 90, 176), 9, 8)
rope((4.5, 0, 185), (0, 0, 1), 13, 21, 4)
for side, h in ((-1, 191.5), (1, 178.5)): rope((9, side * 64, h), (0, 1, 0), 8, 9, 5)
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../Art/Generated/cross.obj"), "w") as f:
    for v in V: f.write("v %.3f %.3f %.3f\n" % tuple(v))
    for u in U: f.write("vt %.4f %.4f\n" % u)
    for name, faces in F.items():
        f.write("usemtl %s\n" % name)
        for t in faces: f.write("f " + " ".join("%d/%d" % (i + 1, i + 1) for i in t) + "\n")
print(len(V), "points", {k: len(v) for k, v in F.items()})
