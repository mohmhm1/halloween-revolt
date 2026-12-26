"""Closes the scarecrow's open hands around the scythe's handle. Reads Art/Generated/hero_rigged.json, writes hero_grip.json
(new places for the points of both hands, and where the handle runs through each fist). Usage: make_grip.py [PREVIEW.png]"""
import heapq, json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ART = os.path.join(HERE, "../Art/Generated/"); sys.path.insert(0, HERE)
d = json.load(open(ART + "hero_rigged.json"))
P, T, I, W = np.array(d["points"]), np.array(d["tris"]), np.array(d["index"]), np.array(d["weight"])
Q, inv = np.unique(np.round(P, 3), axis=0, return_inverse=True); inv = inv.ravel(); F = inv[T]
unit = lambda v: v / np.linalg.norm(v)
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
POLE, FINGER = 1.95, 1.0            # half thickness of the handle at the fists, and of a finger
TIPS = {"index": (52.8, 30.9, 94.7), "middle": (52.9, 27.5, 91.9), "ring": (52.6, 23.4, 89.9), "pinky": (51.6, 19.0, 91.4), "thumb": (45.2, 29.0, 100.3)}
WRIST = np.array([47.77, 15.7, 104.47])

def curl(start, way, bones, R):
    """Folds a chain of finger bones around a circle of radius R about the origin of a plane, each bone resting against it"""
    out = [np.array(start, float)]
    for L in bones:
        far = np.linalg.norm(out[-1]); to = np.arctan2(-out[-1][1], -out[-1][0])
        aim = to - way * np.arcsin(min(1.0, R / max(far, 1e-6)))
        out.append(out[-1] + L * np.array([np.cos(aim), np.sin(aim)]))
    return np.array(out)

def smooth_path(points, n=60):
    """An evenly spaced, rounded path through the joints"""
    seg = np.linalg.norm(np.diff(points, axis=0), axis=1); s = np.r_[0, np.cumsum(seg)]
    fine = np.linspace(0, s[-1], n); path = np.stack([np.interp(fine, s, points[:, i]) for i in range(points.shape[1])], 1)
    for _ in range(110): path[1:-1] = (path[:-2] + 2 * path[1:-1] + path[2:]) / 4
    return fine, path

result, info = P.copy(), {}
for hand, sg in (("hand_r", -1), ("hand_l", 1)):
    flip = np.array([sg, 1, 1.0]); q = Q * flip                 # both hands are worked on as a left one
    h = np.zeros(len(Q)); np.maximum.at(h, inv, ((I == d["bones"].index(hand)) * W).sum(1))
    adj = {}
    for tri in F[(h[F] > .3).all(1)]:
        for i, j in ((0, 1), (1, 2), (2, 0)):
            a, b = tri[i], tri[j]
            if a != b: adj.setdefault(a, set()).add(b); adj.setdefault(b, set()).add(a)
    nodes = np.array(sorted(adj))
    def spread(src, lim):
        D, pq = {src: 0.}, [(0., src)]
        while pq:
            x, u = heapq.heappop(pq)
            if x > D[u]: continue
            for w in adj[u]:
                y = x + np.linalg.norm(q[u] - q[w])
                if y < D.get(w, 1e9) and y < lim: D[w] = y; heapq.heappush(pq, (y, w))
        return D
    lines = {}
    for name, tip in TIPS.items():
        v = nodes[np.argmin(np.linalg.norm(q[nodes] - tip, axis=1))]
        G = spread(v, 13.0); u = np.array(list(G)); g = np.array([G[k] for k in u])
        full = 8.6 if name == "thumb" else 8.2 if name == "pinky" else 10.2
        near = g < full
        fit = [np.polyfit(g[near], q[u[near], i], 2) for i in range(3)]
        lines[name] = (u, g, full, lambda x, fit=fit: np.stack([np.polyval(f, x) for f in fit], -1))
    knuckles = {n: lines[n][3](lines[n][2]) for n in TIPS}
    a = unit(knuckles["index"] - knuckles["pinky"])
    K = np.mean([knuckles[n] for n in ("index", "middle", "ring", "pinky")], 0)
    p = K - WRIST; p = unit(p - a * (p @ a)); n = np.cross(a, p); n *= np.sign(n @ np.array([-1, 0, 0]))
    frame = np.stack([p, n, a])                                 # along the palm to the knuckles, out of the palm, across to the index finger
    loc = lambda x: (x - K) @ frame.T
    # how far the palm sticks out where the handle will lie
    r = loc(q[nodes]); palm = r[(r[:, 0] > -5) & (r[:, 0] < -1) & (np.abs(r[:, 2]) < 3.5)]
    if "-v" in sys.argv:
        print(hand, "axis", a.round(2), "palm", p.round(2), "out", n.round(2), "palm skin", np.percentile(palm[:, 1], [2, 50, 98]).round(1))
        for name in TIPS: print("  ", name, "base", loc(knuckles[name]).round(1), "tip", loc(lines[name][3](0.)).round(1))
    centre = np.array([-1.4, 1.8 + POLE])                       # the handle, against the palm at the root of the fingers
    aims = {"index": 4.3, "middle": 1.4, "ring": -1.5, "pinky": -4.2}
    moved, amount = np.zeros_like(q), np.zeros(len(q))
    for name, (u, g, full, line) in lines.items():
        s = np.linspace(0, full, 60); old = loc(line(full - s))   # from the root to the tip
        if name == "thumb":
            end = np.array([centre[0] + 0.4, centre[1] + POLE + 1.25, 7.5]); t = s / full
            straight = old[0] + (end - old[0]) * t[:, None]; bow = np.sin(np.pi * t) * 0.9
            new = straight + np.stack([np.zeros(60), bow, np.zeros(60)], 1)
        else:
            bones = np.array([.45, .31, .24]) * np.linalg.norm(np.diff(old, axis=0), axis=1).sum()
            flat = curl(old[0, :2] - centre, 1, bones, POLE + FINGER) + centre
            _, new = smooth_path(np.c_[flat, old[0, 2] + (aims[name] - old[0, 2]) * np.array([0, .6, .9, 1.0])])
        def frames(path):
            t = np.gradient(path, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True)
            b = np.array([0, 0, 1.0]) - t * t[:, 2:3]; b /= np.linalg.norm(b, axis=1, keepdims=True)
            return np.stack([t, np.cross(b, t), b], 1)
        A, B = frames(old), frames(new)
        x = loc(q[u]); k = np.argmin(((x[:, None] - old[None]) ** 2).sum(-1), 1)
        rest = x - old[k]; inner = np.einsum("nij,nj->ni", A[k], rest)
        to = new[k] + np.einsum("nij,ni->nj", B[k], inner)
        # only this finger's own points, fading out over its root
        w = 1 - ss(full - 2.2, full + .3, g); w[np.linalg.norm(rest, axis=1) > 3.2] = 0
        better = w > amount[u]; moved[u[better]] = to[better]; amount[u[better]] = w[better]
        if "-v" in sys.argv: print("  ", name, "tip now", new[-1].round(1), "from the handle", np.linalg.norm(new[-1, :2] - centre).round(1))
    # the cuff's straw stays, and the seams between moved and unmoved skin are eased
    soft = amount.copy()
    out = q + ((moved @ frame + K) - q) * soft[:, None]; out[amount == 0] = q[amount == 0]
    out *= flip
    hit = amount[inv] > 0; result[hit] = P[hit] + (out - Q)[inv][hit]
    info[hand] = {"through": ((K + frame.T @ np.array([*centre, 0.2])) * flip).tolist(), "along": (a * flip).tolist(), "palm": (p * flip).tolist(), "out": (n * flip).tolist()}
json.dump({"points": result.round(4).tolist(), "hands": info}, open(ART + "hero_grip.json", "w")); print(json.dumps(info))

if len(sys.argv) > 1 and sys.argv[1].endswith(".png"):
    from PIL import Image
    from glb_preview import render
    U = np.array(d["uv"]); skin = Image.open(ART + "hero_color.png").convert("RGB"); sheet = Image.new("RGB", (2100, 1400))
    for row, hand in enumerate(("hand_r", "hand_l")):
        h = info[hand]; h = {k: np.array(v) for k, v in h.items()}
        w = ((I == d["bones"].index(hand)) * W).sum(1); t = T[(w[T] > .5).all(1)]
        ring = np.linspace(0, 2 * np.pi, 40); up = np.linspace(-14, 14, 60); e1, e2 = h["palm"], h["out"]
        cyl = (h["through"] + up[:, None, None] * h["along"] + POLE * (np.cos(ring)[None, :, None] * e1 + np.sin(ring)[None, :, None] * e2)).reshape(-1, 3)
        q0 = np.array([[i * 40 + j, i * 40 + j + 1, i * 40 + j + 40] for i in range(59) for j in range(39)]); q1 = np.array([[i * 40 + j + 1, i * 40 + j + 41, i * 40 + j + 40] for i in range(59) for j in range(39)])
        PP = np.r_[result, cyl]; UU = np.r_[U, np.tile([[.5, .5]], (len(cyl), 1))]; TT = np.r_[t, len(P) + q0, len(P) + q1]
        for col, (right, upw) in enumerate(((h["along"], -h["palm"]), (-h["along"], -h["palm"]), (h["out"], -h["palm"]))):
            sheet.paste(render(PP, UU, np.r_[TT, TT, TT], skin, right, upw, mid=h["through"], span=30), (col * 700, row * 700))
    sheet.save(sys.argv[1])
