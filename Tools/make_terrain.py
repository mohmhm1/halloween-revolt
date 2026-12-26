"""Sculpts the village snow: drifts, hills that close off the horizon, trodden paths and footprints. Writes Art/Generated/terrain.json"""
import json
import math
import os
import numpy as np

here = os.path.dirname(os.path.abspath(__file__))
rng = np.random.default_rng(12)
inner = np.arange(-2520, 2521, 14.0)
outer, step, at = [], 20.0, 2520.0
while at < 15000:
    at += step; step = min(step * 1.09, 260); outer.append(at)
axis = np.concatenate([-np.array(outer)[::-1], inner, outer])
X, Y = np.meshgrid(axis, axis, indexing="ij")
R, A = np.hypot(X, Y), np.arctan2(Y, X)
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))

def noise(size, seed):
    g = np.random.default_rng(seed).random((64, 64))
    u, v = (X / size) % 64, (Y / size) % 64
    i, j = np.floor(u).astype(int), np.floor(v).astype(int); a, b = u - i, v - j
    a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b); i2, j2 = (i + 1) % 64, (j + 1) % 64
    return (g[i, j] * (1 - a) + g[i2, j] * a) * (1 - b) + (g[i, j2] * (1 - a) + g[i2, j2] * a) * b - .5

rough = noise(230, 1) * .6 + noise(90, 2) * .3 + noise(40, 3) * .12
path = 1 - ss(-120, 130, R - 980 - 260 * noise(420, 4))
for angle in (22, 68, 112, 158, 202, 248, 292, 338):  # a path from the square to every door
    t = math.radians(angle)
    along, across = X * math.cos(t) + Y * math.sin(t), -X * math.sin(t) + Y * math.cos(t)
    bend = 60 * np.sin(along / 260 + angle)
    path = np.maximum(path, (1 - ss(60, 170, np.abs(across - bend) + 60 * noise(120, 5))) * ss(500, 800, along) * (1 - ss(1980, 2150, along)))

Z = 16 + noise(700, 6) * 34 + rough * 26
Z = Z * (1 - path) + path * (rough * 9 + noise(26, 21) * 7 - 4)
crag = 1 - 2 * np.abs(noise(1100, 31)); crag2 = 1 - 2 * np.abs(noise(480, 32))
Z += ss(3150, 5200, R) * (300 + noise(1500, 7) * 700 + crag2 * 60) + ss(6500, 13000, R) * (500 + noise(3000, 8) * 2400 + np.abs(crag) * 420 + crag2 * 90)
Z += np.exp(-((R - 2930) / 210) ** 2) * (45 + 50 * noise(330, 9))  # snow ploughed up against the fence

for _ in range(75):  # lines of footprints wandering across the square
    x, y, h = *rng.uniform(-1900, 1900, 2), rng.uniform(0, 6.28)
    for n in range(rng.integers(12, 34)):
        h += rng.normal(0, .13); x += math.cos(h) * 62; y += math.sin(h) * 62
        s = 13 if n % 2 else -13
        px, py = x - math.sin(h) * s, y + math.cos(h) * s
        i, j = np.searchsorted(axis, (px, py))
        if not (6 < i < len(axis) - 6 and 6 < j < len(axis) - 6 and math.hypot(px, py) < 2450): continue
        sl = (slice(i - 4, i + 5), slice(j - 4, j + 5))
        dx, dy = X[sl] - px, Y[sl] - py
        d = np.hypot((dx * math.cos(h) + dy * math.sin(h)) / 21, (-dx * math.sin(h) + dy * math.cos(h)) / 12)
        deep = 4 + 9 * (1 - path[sl])
        Z[sl] += -deep * np.exp(-d ** 4) + deep * .3 * np.exp(-((d - 1.5) / .35) ** 2)

n = len(axis); idx = np.arange(n * n).reshape(n, n)
a, b, c, d = idx[:-1, :-1].ravel(), idx[1:, :-1].ravel(), idx[1:, 1:].ravel(), idx[:-1, 1:].ravel()
tris = np.concatenate([np.stack([a, c, b], 1), np.stack([a, d, c], 1)])
json.dump({"points": np.stack([X, Y, Z], -1).reshape(-1, 3).round(2).tolist(), "tris": tris.tolist(), "path": path.ravel().round(3).tolist()},
          open(os.path.join(here, "../Art/Generated/terrain.json"), "w"))
print("terrain points", n * n, "triangles", len(tris), "play area height", Z[R < 2400].min().round(), Z[R < 2400].max().round())
