"""Tries out how the scarecrow holds and swings the scythe, without Unreal: the same sums as RevoltGrip.cpp. Usage: pose_preview.py OUT.png [MOVE...]"""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); ART = HERE + "/../Art/Generated/"
from glb_preview import render
from grip_moves import MOVES, CARRY, HELD
unit = lambda v: np.array(v, float) / np.linalg.norm(v)
def q2m(q):
    x, y, z, w = q; return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
def about(axis, a):
    k = unit(axis); K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]]); return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K
def basis(a, b):
    """columns: a, b made square to a, and their cross"""
    a = unit(a); b = unit(np.array(b) - a * (a @ b)); return np.stack([a, b, np.cross(a, b)], 1)
def power(R, t):
    a = np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1))
    return np.eye(3) if a < 1e-5 else about([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]], a * t)

d = json.load(open(ART + "hero_rigged.json")); grip = json.load(open(ART + "hero_grip.json"))
P, U, T, I, W = np.array(grip["points"]), np.array(d["uv"]), np.array(d["tris"]), np.array(d["index"]), np.array(d["weight"])
B = json.load(open(HERE + "/mannequin_bones.json")); REST = {b: np.array(v["at"]) for b, v in B.items()}
CHAIN = {b: [] for b in B}
for b in B:
    p = B[b]["parent"]
    while p in B: CHAIN[p].append(b); p = B[p]["parent"]
HAND = {s: {k: np.array(v) for k, v in grip["hands"]["hand_" + s].items()} for s in "lr"}
bend = lambda z: 7 * np.sin((z + 85) / 165 * np.pi * 1.5)
slope = lambda z: 7 * np.pi * 1.5 / 165 * np.cos((z + 85) / 165 * np.pi * 1.5)

def lerp_pose(a, b, t):
    out = {k: None if a[k] is None or b[k] is None else np.array(a[k]) * (1 - t) + np.array(b[k]) * t for k in ("G", "yaw", "lean", "own", "zr", "zl")}
    A, C = basis(a["D"], a["B"]), basis(b["D"], b["B"]); R = power(C @ A.T, t) @ A; out["D"], out["B"] = R[:, 0], R[:, 1]
    return out
def at_time(keys, t):
    if t <= keys[0][0]: return keys[0][1]
    for (t0, a), (t1, b) in zip(keys, keys[1:]):
        if t <= t1: x = (t - t0) / (t1 - t0); return lerp_pose(a, b, x)
    return keys[-1][1]

def solve(pose):
    M = {b: (np.eye(3), np.zeros(3)) for b in B}                       # rest pose to now: x -> R x + o
    place = lambda b: M[b][0] @ REST[b] + M[b][1]
    def turn(b, R):
        c = place(b)
        for k in [b] + CHAIN[b]: M[k] = (R @ M[k][0], R @ M[k][1] + c - R @ c)
    # the chest: yaw to its left, lean forward
    z = np.array([0, 0, 1.0])
    want = about(z, -np.radians(pose["yaw"])) @ about([1, 0, 0], -np.radians(pose["lean"]))
    for b in ("spine_01", "spine_02", "spine_03", "spine_04", "spine_05"): turn(b, power(want, pose["own"] / 5))
    turn("head", power(want.T, pose["own"] * .75))
    mid = (place("upperarm_l") + place("upperarm_r")) / 2; line = place("upperarm_r") - place("upperarm_l"); line[2] = 0
    R = unit(line); F = np.cross(R, z); H = np.stack([F, R, z], 1)
    S = basis(H @ pose["B"], H @ pose["D"]); X = np.cross(H @ unit(pose["B"]), H @ unit(pose["D"]))
    D = unit(H @ np.array(pose["D"])); Y = H @ np.array(pose["B"], float); Y = unit(Y - D * (D @ Y)); S = np.stack([np.cross(Y, D), Y, D], 1)
    on = lambda zz: S @ np.array([0, bend(zz), zz]); origin = mid + H @ np.array(pose["G"]) - on(pose["zr"])
    miss = {}
    for s, sg in (("r", 1), ("l", -1)):
        if pose["z" + s] is None: continue
        zz = float(pose["z" + s]); sh = place("upperarm_" + s); a0, b0, c0 = REST["upperarm_" + s], REST["lowerarm_" + s], REST["hand_" + s]
        L1, L2 = np.linalg.norm(b0 - a0), np.linalg.norm(c0 - b0); e0 = unit(c0 - b0); h = HAND[s]
        tries = [zz] if s == "r" else [zz] + [v for k in range(1, 14) for v in (zz + 3 * k, zz - 3 * k) if -78 < v < pose["zr"] - 13]
        best = None
        for v in tries:
            G = origin + on(v); axis = unit(S @ np.array([0, slope(v), 1.0])); e = unit(G - sh)
            hint = H @ unit([-.35, .75 * sg, -.75])
            for _ in range(5):
                N = basis(axis, e) @ basis(h["along"], e0).T; w = G - N @ (h["through"] - c0); r = w - sh; far = np.linalg.norm(r)
                reach = np.clip(far, 12, (L1 + L2) * .985); u = r / far
                ca = np.clip((L1**2 + reach**2 - L2**2) / (2 * L1 * reach), -1, 1); side = unit(hint - u * (u @ hint))
                el = sh + L1 * (u * ca + side * np.sqrt(1 - ca * ca)); e = unit(sh + u * reach - el)
            off = abs(far - reach)
            if best is None or off < best[0] - .5: best = (off, el, sh + u * reach, N, v)
            if off < .5: break
        off, el, w, N, v = best; miss[s] = (round(float(off), 1), round(v))
        n0 = np.cross(b0 - a0, c0 - b0); n1 = np.cross(el - sh, w - el)
        A = basis(el - sh, n1) @ basis(b0 - a0, n0).T; E = basis(w - el, n1) @ basis(c0 - b0, n0).T
        # half of the wrist's twist belongs to the forearm
        rel = N @ E.T; ax = unit(w - el); v3 = np.array([rel[2, 1] - rel[1, 2], rel[0, 2] - rel[2, 0], rel[1, 0] - rel[0, 1]]) @ ax
        tw = 2 * np.arctan2(v3, 1 + np.trace(rel)); miss[s] += (round(np.degrees(tw)), round(np.degrees(np.arccos(np.clip(unit(w - el) @ (N @ e0), -1, 1)))))
        E = about(ax, tw * .5) @ E
        for b, R0, at, r0 in (("upperarm_", A, sh, a0), ("lowerarm_", E, el, b0), ("hand_", N, w, c0)): M[b + s] = (R0, at - R0 @ r0)
        if s == "r": origin = w + N @ (h["through"] - c0) - on(pose["zr"])
    V = np.zeros_like(P)
    for k, b in enumerate(d["bones"]):
        R0, o = M[b]; V += ((I == k) * W).sum(1)[:, None] * (P @ R0.T + o)
    return V, S, origin, miss

SV, SF, SU = [], [], []
for l in open(ART + "scythe.obj"):
    q = l.split()
    if l.startswith("v "): SV.append([float(x) for x in q[1:]])
    elif l.startswith("usemtl"): col = {"Wood": 0, "Collar": 1, "Blade": 2, "Edge": 3}[q[1]]
    elif l.startswith("f"): SF.append([int(x.split("/")[0]) - 1 for x in q[1:]]); SU.append(col)
SV, SF, SU = np.array(SV), np.array(SF), np.array(SU)
skin = Image.open(ART + "hero_color.png").convert("RGB"); strip = Image.new("RGB", (2048, 2112)); strip.paste(skin, (0, 0))
for k, c in enumerate(((120, 80, 45), (90, 90, 95), (150, 155, 165), (240, 240, 245))): strip.paste(c, (k * 512, 2048, k * 512 + 512, 2112))
def picture(pose, view, size=420, span=270, mid=(0, 10, 110)):
    V, S, o, miss = solve(pose); sv = SV @ S.T + o; n = len(V); m = len(SV)
    tri = sv[SF].reshape(-1, 3); f2 = np.arange(len(tri)).reshape(-1, 3) + n
    uv = np.r_[U * [1, 2048 / 2112], np.repeat(np.stack([(SU + .5) / 4, np.full(len(SU), .985)], 1), 3, 0)]
    r, u = {"front": ((1, 0, 0), (0, 0, 1)), "back": ((-1, 0, 0), (0, 0, 1)), "side": ((0, 1, 0), (0, 0, 1)), "left": ((0, -1, 0), (0, 0, 1)),
            "top": ((-1, 0, 0), (0, 1, 0)), "game": ((-1, 0, 0), (0, .3, .95))}[view]
    img = render(np.r_[V, tri], uv, np.r_[T, np.repeat(f2, 6, 0)], strip, r, u, size=size, span=span, mid=np.array(mid, float), unreal=True); return img, miss

if __name__ == "__main__":
    moves = sys.argv[2:] or ["carry"]; rows = []
    for name in moves:
        keys = [(0, {"carry": CARRY, "held": HELD}[name])] if name in ("carry", "held") else MOVES[name]
        times = [0] if len(keys) == 1 else np.linspace(keys[0][0], keys[-1][0], 9)
        for view in (("front", "back", "side", "left", "game", "top") if len(keys) == 1 else ("game", "side", "top")):
            cells = []
            for t in times:
                img, miss = picture(at_time(keys, t), view, size=420, span=250 if view != 'top' else 300); ImageDraw.Draw(img).text((6, 6), "%s %s %.2f\nr%s l%s" % (name, view, t, miss["r"], miss.get("l")), fill=(150, 0, 0)); cells.append(img)
            rows.append(cells)
    flat = [c for r in rows for c in r] if all(len(r) == 1 for r in rows) else None
    if flat: rows = [flat[i:i + 6] for i in range(0, len(flat), 6)]
    sheet = Image.new("RGB", (420 * max(map(len, rows)), 420 * len(rows)))
    for y, r in enumerate(rows):
        for x, c in enumerate(r): sheet.paste(c, (x * 420, y * 420))
    sheet.save(sys.argv[1])
