"""Finds the strips that join the scarecrow's sleeves to his coat: lifts his arms and drops every triangle that stretches. Writes Art/Generated/hero_film_tris.json"""
import json, os
import numpy as np
A = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../Art/Generated/")
d = json.load(open(A + "hero_rigged.json")); P, T = np.array(d["points"]), np.array(d["tris"])
I, W = np.array(d["index"]).astype(int), np.array(d["weight"], float); W = W / W.sum(1, keepdims=True)
bad = np.zeros(len(T), bool)
for side, sign in (("_l", 1), ("_r", -1)):
    arm = np.array([b.endswith(side) and any(k in b for k in ("upperarm", "lowerarm", "hand", "thumb", "index", "middle", "ring", "pinky")) for b in d["bones"]])
    a = (W * arm[I]).sum(1); pivot = np.array([sign * 21, 0, 146.0]) if not len(P[a > .9]) else None
    top = P[a > .5]; pivot = top[top[:, 2] > np.quantile(top[:, 2], .97)].mean(0)
    for angle in (45, 75):
        t = np.radians(angle) * -sign; q = P - pivot
        turned = np.stack([q[:, 0] * np.cos(t) + q[:, 2] * np.sin(t), q[:, 1], -q[:, 0] * np.sin(t) + q[:, 2] * np.cos(t)], 1) + pivot
        new = P * (1 - a[:, None]) + turned * a[:, None]
        for i, j in ((0, 1), (1, 2), (2, 0)):
            old = np.linalg.norm(P[T[:, i]] - P[T[:, j]], axis=1); now = np.linalg.norm(new[T[:, i]] - new[T[:, j]], axis=1)
            low = np.minimum(P[T[:, i], 2], P[T[:, j], 2]) < pivot[2] - 22  # the armpit itself may stretch
            bad |= low & (now > 3.5) & (now > old * 2.6)
    print(side, "pivot", pivot.round(), "arm points", (a > .5).sum())
# crumbs that the cut leaves floating
keep = T[~bad]; weld = np.unique(np.round(P, 2), axis=0, return_inverse=True)[1].ravel(); label = np.arange(weld.max() + 1)
while True:
    low = label[weld[keep]].min(1); new = label.copy()
    for k in range(3): np.minimum.at(new, weld[keep[:, k]], low)
    if (new == label).all(): break
    label = new
part = label[weld[keep[:, 0]]]; names, sizes = np.unique(part, return_counts=True); print(len(names), "parts", np.sort(sizes)[::-1][:6]); keep = keep[np.isin(part, names[sizes > 2000])]
json.dump(keep.tolist(), open(A + "hero_film_tris.json", "w")); print(bad.sum(), "of", len(T), "triangles dropped")
