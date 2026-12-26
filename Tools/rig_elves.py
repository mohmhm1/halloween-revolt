"""Fits the generated characters (two elves and Santa) to the mannequin's skeleton while keeping their own proportions: the elf is only turned at its
joints into the skeleton's rest pose, and the joints move to where the elf has them.
python3 Tools/rig_elves.py [sheet.png] [names, for example santa]   then, in the open editor, Tools/import_elves.py
Model space: +X its left, +Y up, +Z front. Unreal space here: +X left, +Y front, +Z up, in cm."""
import json
import os
import sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from glb_preview import load, render
ART = os.path.join(HERE, "../Art/Generated/")
BONES = json.load(open(HERE + "/mannequin_bones.json"))
AT = {k: np.array(v["at"]) for k, v in BONES.items()}
SCALE, FORWARD = 178.0, .04
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
to_ue = lambda p: np.stack([p[..., 0], p[..., 2] + FORWARD, p[..., 1] + .49], -1) * SCALE

ELVES = {
    "elf_a": dict(shoulder=(.150, .135, -.050), elbow=(.225, .030, -.045), wrist=(.268, -.095, -.005), hip=(.075, -.175, -.025), knee=(.100, -.290, -.025), ankle=(.110, -.420, -.055),
                  gap=([-.24, -.195, -.165, -.135, -.105, -.075, -.045, -.015, .02], [.222, .225, .199, .197, .185, .170, .160, .154, .150]), seam=.150, armpit=.02,
                  chin=([-.12, -.06, 0, .04, .09], [.235, .225, .205, .180, .155]), neck=(0, .195, -.055), head=(0, .235, -.045)),
    "elf_b": dict(shoulder=(.138, .175, -.045), elbow=(.210, .050, -.045), wrist=(.275, -.095, -.005), hip=(.070, -.150, -.030), knee=(.098, -.285, -.035), ankle=(.105, -.420, -.055),
                  gap=([-.24, -.195, -.165, -.135, -.105, -.075, -.045, -.015, .015, .07], [.205, .214, .191, .200, .194, .182, .173, .148, .143, .135]), seam=.135, armpit=.07,
                  chin=([-.12, -.06, 0, .04, .10], [.285, .265, .235, .200, .185]), neck=(0, .230, -.055), head=(0, .270, -.045)),
    # legs: where the coat hands over from hips to thighs. top: height of the shoulders. toes: where the boot bends.
    "santa": dict(shoulder=(.155, .250, -.040), elbow=(.232, .110, -.038), wrist=(.255, -.040, .012), hip=(.085, -.095, -.015), knee=(.115, -.280, -.020), ankle=(.130, -.420, -.040),
                  gap=([-.18, -.14, -.12, -.11, -.10, -.08, -.06, -.04, -.02, 0, .02, .04, .06], [.205, .210, .215, .195, .189, .186, .190, .187, .181, .172, .168, .165, .163]), seam=.160, armpit=.08,
                  chin=([-.10, -.05, 0, .03, .06, .09, .12], [.390, .370, .345, .320, .290, .250, .210]), neck=(0, .300, -.045), head=(0, .345, -.030), legs=(.065, .20), top=.34, toes=(.045, .085)),
}


def swing(u, v):
    """The smallest rotation that turns direction u to v"""
    u, v = u / np.linalg.norm(u), v / np.linalg.norm(v)
    c = np.cross(u, v); K = np.array([[0, -c[2], c[1]], [c[2], 0, -c[0]], [-c[1], c[0], 0]])
    return np.eye(3) + K + K @ K / (1 + u @ v)


def quat(q):
    x, y, z, w = q
    return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])


def rig(name, e):
    _, P, U, F, images = load(ART + name + ".glb")
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    right = P[:, 0] < 0
    j = {k: np.array(e[k], float) for k in ("shoulder", "elbow", "wrist", "hip", "knee", "ankle")}
    Q = np.stack([x, y, z], -1)
    d2 = j["wrist"] - j["elbow"]; L2 = np.linalg.norm(d2); d2 /= L2

    arm = np.where(y < e["armpit"], (x > np.interp(y, *e["gap"])) * 1.0, ss(e["seam"] - .03, e["seam"] + .025, x) * (y < e.get("top", .30)))
    arm *= y > -.26
    t2 = (Q - j["elbow"]) @ d2
    fore, hand = ss(-.022, .022, t2), ss(-.012, .012, t2 - L2)
    leg = ss(*e.get("legs", (-j["hip"][1] - .05, -j["hip"][1] + .06)), -y)
    calf = ss(-.022, .022, j["knee"][1] - y)
    foot = ss(-.018, .018, j["ankle"][1] + .02 - y)
    ball = ss(*e.get("toes", (.02, .05)), z) * foot
    left = ss(-.035, .035, P[:, 0])
    head = ss(-.012, .014, y - np.interp(z, *e["chin"])) * (1 - arm)

    W = {}
    def add(n, w): W[n] = W.get(n, 0) + w
    for sfx, mine, share in (("_l", ~right, left), ("_r", right, 1 - left)):
        m = mine * arm
        add("upperarm" + sfx, m * (1 - fore)); add("lowerarm" + sfx, m * fore * (1 - hand)); add("hand" + sfx, m * fore * hand)
        k = (1 - arm) * leg * share
        add("thigh" + sfx, k * (1 - calf)); add("calf" + sfx, k * calf * (1 - foot)); add("foot" + sfx, k * calf * foot * (1 - ball)); add("ball" + sfx, k * calf * foot * ball)
    trunk = (1 - arm) * (1 - leg)
    add("head", trunk * head); trunk = trunk * (1 - head)
    collar = ss(.05, .13, x) * ss(j["shoulder"][1] - .09, j["shoulder"][1] - .02, y) * .5
    for sfx, mine in (("_l", ~right), ("_r", right)):
        add("clavicle" + sfx, trunk * collar * mine)
    trunk = trunk * (1 - collar)
    spine = ["pelvis", "spine_01", "spine_02", "spine_03", "spine_04", "spine_05", "neck_01"]
    low, top = j["hip"][1], e["neck"][1]
    marks = [low + (top - low) * f for f in (.05, .17, .30, .45, .62, .80, 1.02)]
    for i, n in enumerate(spine):
        add(n, trunk * np.interp(y, marks, np.eye(7)[i]))

    # soften the joints by sharing weights between neighbours, treating texture seams as joined
    order = sorted(W); w = np.stack([W[n] for n in order], 1); w /= w.sum(1, keepdims=True)
    _, same = np.unique(P.round(5), axis=0, return_inverse=True); same = same.ravel(); count = np.bincount(same)
    joined = np.zeros((len(count), len(order))); np.add.at(joined, same, w); joined /= count[:, None]
    E = np.unique(np.sort(np.concatenate([same[F[:, [0, 1]]], same[F[:, [1, 2]]], same[F[:, [2, 0]]]]), 1), axis=0); E = E[E[:, 0] != E[:, 1]]
    deg = np.bincount(E.ravel(), minlength=len(count))[:, None] + 1e-9
    for _ in range(10):
        near = np.zeros_like(joined); np.add.at(near, E[:, 0], joined[E[:, 1]]); np.add.at(near, E[:, 1], joined[E[:, 0]])
        joined = .4 * joined + .6 * near / deg
    w = joined[same]

    # joints: the elf's own distances, laid out along the mannequin's directions
    J, move = {}, {}
    for sfx, s in (("_l", 1), ("_r", -1)):
        g = {k: to_ue(v * [s, 1, 1]) for k, v in j.items()}
        def chain(a, b, c, top_, mid_, end_):
            u, v = AT[mid_ + sfx] - AT[top_ + sfx], AT[end_ + sfx] - AT[mid_ + sfx]
            A = g[a]; B = A + u / np.linalg.norm(u) * np.linalg.norm(g[b] - g[a]); C = B + v / np.linalg.norm(v) * np.linalg.norm(g[c] - g[b])
            J[top_ + sfx], J[mid_ + sfx], J[end_ + sfx] = A, B, C
            R1, R2 = swing(g[b] - g[a], u), swing(g[c] - g[b], v)
            move[top_ + sfx], move[mid_ + sfx] = (R1, A - R1 @ g[a]), (R2, B - R2 @ g[b])
            return R2, C - R2 @ g[c]
        move["hand" + sfx] = chain("shoulder", "elbow", "wrist", "upperarm", "lowerarm", "hand")
        chain("hip", "knee", "ankle", "thigh", "calf", "foot")
        move["foot" + sfx] = move["ball" + sfx] = (np.eye(3), J["foot" + sfx] - g["ankle"])
        J["ball" + sfx] = J["foot" + sfx] + [2 * s, .085 * SCALE, -(.07 - .02) * SCALE]
        J["clavicle" + sfx] = J["upperarm" + sfx] * [.12, 1, 1] + [0, 0, 1.5]
    J["pelvis"] = (J["thigh_l"] + J["thigh_r"]) / 2 + [0, 0, 2.4]
    J["neck_01"], J["head"] = to_ue(np.array(e["neck"])), to_ue(np.array(e["head"]))
    J["neck_02"] = (J["neck_01"] + J["head"]) / 2
    for n in spine[1:6]:
        f = (AT[n] - AT["pelvis"])[2] / (AT["neck_01"] - AT["pelvis"])[2]
        J[n] = J["pelvis"] + (J["neck_01"] - J["pelvis"]) * f
    base, out = to_ue(P), np.zeros_like(P)
    for i, n in enumerate(order):
        R, o = move.get(n, (np.eye(3), np.zeros(3)))
        out += w[:, i:i+1] * (base @ R.T + o)
    drop = np.percentile(out[:, 2], .05); out[:, 2] -= drop
    for n in J:
        J[n] = J[n] - [0, 0, drop]

    # every bone keeps the mannequin's own rotation; small helper bones shrink with the limb they sit on
    new, local = {}, {}
    for n, b in BONES.items():
        if b["parent"] == "None":
            new[n] = AT[n]; continue
        p = b["parent"]
        if n in J:
            new[n] = J[n]
        elif n.startswith("ik_foot") and n[-2:] in ("_l", "_r"):
            new[n] = J["foot" + n[-2:]]
        elif n.startswith("ik_hand") and n not in ("ik_hand_root",):
            new[n] = J["hand_l" if n.endswith("_l") else "hand_r"]
        else:
            kids = [k for k in J if BONES[k]["parent"] == p]
            size = np.mean([np.linalg.norm(J[k] - new[p]) / max(np.linalg.norm(AT[k] - AT[p]), 1) for k in kids]) if kids else .8
            new[n] = new[p] + (AT[n] - AT[p]) * (size if p != "root" else 1)
        local[n] = (quat(BONES[p]["rot"]).T @ (new[n] - new[p])).round(4).tolist()

    N = np.zeros((len(count), 3)); fn = np.cross(out[F[:, 2]] - out[F[:, 0]], out[F[:, 1]] - out[F[:, 0]])  # Unreal is left-handed
    for k in range(3):
        np.add.at(N, same[F[:, k]], fn)
    N = (N / (np.linalg.norm(N, axis=1)[:, None] + 1e-12))[same]
    top4 = np.argsort(-w, 1)[:, :4]; val = np.take_along_axis(w, top4, 1); val /= val.sum(1, keepdims=True)
    json.dump({"points": out.round(4).tolist(), "normals": N.round(4).tolist(), "uv": U.round(6).tolist(), "tris": F.tolist(), "bones": order,
               "index": top4.tolist(), "weight": val.round(4).tolist(), "local": local}, open(ART + name + "_rigged.json", "w"))
    colour = images[0].resize((2048, 2048), Image.LANCZOS); colour.save(ART + name + "_color.png")
    images[1].resize((2048, 2048), Image.LANCZOS).save(ART + name + "_roughness.png")
    print(name, "points", len(out), "height", out[:, 2].max().round(1), "hip height", J["thigh_l"][2].round(1), "outward normals", bool((N * (out - out.mean(0))).sum() > 0))
    return out, U, F, colour, w, order, new


if __name__ == "__main__":
    chosen = {n: ELVES[n] for n in sys.argv[2:] or ELVES}
    sheet = Image.new("RGB", (2100, 700 * len(chosen)))
    for row, (name, e) in enumerate(chosen.items()):
        out, U, F, colour, w, order, new = rig(name, e)
        if len(sys.argv) < 2:
            continue
        mid, span = np.array([0, 0, 88.]), 190
        tint = Image.fromarray((np.repeat(np.random.default_rng(4).random((1, len(order), 3)), 4, 0) * 255).astype("u1"))
        uv = np.stack([(np.argmax(w, 1) + .5) / len(order), np.full(len(out), .5)], -1)
        sheet.paste(render(out, U, F, colour, [1, 0, 0], [0, 0, 1], mid=mid, span=span), (0, row * 700))
        sheet.paste(render(out, uv, F, tint, [1, 0, 0], [0, 0, 1], mid=mid, span=span), (700, row * 700))
        sheet.paste(render(out, uv, F, tint, [0, -1, 0], [0, 0, 1], mid=mid, span=span), (1400, row * 700))
        from PIL import ImageDraw
        d = ImageDraw.Draw(sheet)
        for n, p in new.items():
            for col, h in ((700, p[0]), (1400, -p[1])):
                cx, cy = col + (h / span + .5) * 700, row * 700 + (.5 - (p[2] - 88) / span) * 700
                d.ellipse([cx - 3, cy - 3, cx + 3, cy + 3], fill=(255, 0, 0))
    if len(sys.argv) > 1:
        sheet.save(sys.argv[1])
