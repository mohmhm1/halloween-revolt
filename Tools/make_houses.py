"""Splits the Fab medieval houses into two houses and the bridge between them, and lays snow on the roofs.
python3 Tools/make_houses.py   then, in the open editor, Tools/import_houses.py"""
import json, os, struct
import numpy as np
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../Art/Fab/houses/")
raw = open(HERE + "village_houses.glb", "rb").read()
n = struct.unpack("<I", raw[12:16])[0]
doc, blob = json.loads(raw[20:20 + n]), raw[28 + n:]
KIND = {5121: "u1", 5126: "<f4", 5125: "<u4", 5123: "<u2"}
WIDE = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
ROOF, WINDOW, SNOW = 9, 7, "Snow"   # which of the pack's meshes are the slate roof panel and the window


def read(i):
    a = doc["accessors"][i]; v = doc["bufferViews"][a["bufferView"]]; k = WIDE[a["type"]]; t = np.dtype(KIND[a["componentType"]])
    at, step = v.get("byteOffset", 0) + a.get("byteOffset", 0), v.get("byteStride", 0)
    if step and step != k * t.itemsize:
        return np.stack([np.frombuffer(blob, t, k, at + step * r) for r in range(a["count"])])
    return np.frombuffer(blob, t, a["count"] * k, at).reshape(-1, k)


def turn(q):
    x, y, z, w = q
    return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])


meshes = []
for m in doc["meshes"]:
    p = m["primitives"][0]; a = p["attributes"]
    meshes.append((read(a["POSITION"]).astype(float), read(a["NORMAL"]).astype(float), read(a["TEXCOORD_0"]).astype(float),
                   read(p["indices"]).reshape(-1, 3).astype(np.int64), doc["materials"][p["material"]]["name"]))


def noise(x, z):
    return (np.sin(x*1.7+z*.6) + np.sin(z*2.3-x*.9+1.3) + .6*np.sin(x*4.1+z*3.7) + .4*np.sin(x*8.3-z*7.1)) / 3


def snow_on(panels):
    """A drift over each roof panel, rounded off where the roof ends."""
    out = []
    for M, t in panels:
        axes = [M @ v for v in np.eye(3)]
        up = np.cross(axes[1], axes[0]); up /= np.linalg.norm(up); up = up if up[1] > 0 else -up
        if up[1] < .25:
            continue
        g = np.linspace(0, 4, 25); a, b = [q.ravel() for q in np.meshgrid(g, g)]
        top = t + np.outer(a, axes[0]) + np.outer(b, axes[1]) + up * .10 * np.linalg.norm(axes[2])
        near = np.full(len(top), .5)
        for r in (.05, .12, .2, .3, .4):
            for k in range(12):
                c, s = np.cos(k * np.pi / 6), np.sin(k * np.pi / 6)
                q = top + r * (c * axes[0] / np.linalg.norm(axes[0]) + s * axes[1] / np.linalg.norm(axes[1]))
                inside = np.zeros(len(q), bool)
                for M2, t2 in panels:
                    l = (q - t2) @ np.linalg.inv(M2).T
                    inside |= (l[:, 0] > -.01) & (l[:, 0] < 4.01) & (l[:, 1] > -.01) & (l[:, 1] < 4.01) & (abs(l[:, 2]) < .3)
                near = np.where(inside, near, np.minimum(near, r - .05))
        thick = .20 * np.sqrt(np.clip(near / .4, 0, 1)) * (1 + .45 * noise(top[:, 0], top[:, 2])) + .01
        P = top + up * thick[:, None]
        i = np.arange(24 * 25).reshape(24, 25)[:, :24].ravel(); F = np.concatenate([np.stack([i, i+1, i+25], 1), np.stack([i+1, i+26, i+25], 1)])
        if (np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]) @ up).sum() < 0:
            F = F[:, ::-1]
        N = np.zeros_like(P); fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
        for k in range(3):
            np.add.at(N, F[:, k], fn)
        N /= np.linalg.norm(N, axis=1)[:, None]
        out.append((P, N, P[:, [0, 2]] / 3.0, F, SNOW))
    return out


parts = {"house_tower": [], "bridge": [], "house_wide": []}
for node in doc["nodes"]:
    if "mesh" not in node:
        continue
    M = turn(node.get("rotation", [0, 0, 0, 1])) @ np.diag(node.get("scale", [1, 1, 1])); t = np.array(node.get("translation", [0, 0, 0]), float)
    z = (meshes[node["mesh"]][0] @ M.T + t)[:, 2]; mid = (z.min() + z.max()) / 2
    parts["house_tower" if mid < 8.45 else "bridge" if mid < 14.5 else "house_wide"].append((node["mesh"], M, t))



def block(c, s, mat, taper=1.0):
    """A box, or with taper a pyramid-like cap. Flat shaded."""
    P, N, F = [], [], []
    for d in range(3):
        for e in (-1, 1):
            q = []
            for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                v = np.zeros(3); v[d] = e; v[(d+1) % 3] = a; v[(d+2) % 3] = b
                k = taper if v[1] > 0 else 1.0
                q.append(v * np.array(s) / 2 * [k, 1, k] + c)
            m = np.cross(q[1] - q[0], q[2] - q[0]) * e; m /= np.linalg.norm(m) + 1e-9
            i = len(P); P += q; N += [m] * 4; F += [[i, i+1, i+2], [i, i+2, i+3]] if e > 0 else [[i, i+2, i+1], [i, i+3, i+2]]
    return np.array(P), np.array(N), np.array(P)[:, :2], np.array(F), mat


def tilt(deg):
    a = np.radians(deg); return np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1.0]])


# a street lamp from the pack's own scanned beam, with an iron lantern hung on it
rng = np.random.default_rng(4)
beam = lambda s, r, t: (5, tilt(r) @ np.diag(s), np.array(t, float))
parts["lamp"] = [beam([.72, 1.36, .72], 0, [0, 1.5, 0]), beam([.42, .40, .42], 90, [-.30, 3.12, 0]), beam([.34, .30, .34], 45, [-.22, 2.86, 0])]
L = np.array([-.62, 2.62, 0])
lantern = [block(L + [0, .43, 0], [.018, .16, .018], "Iron"), block(L + [0, .29, 0], [.36, .13, .36], "Iron", .25), block(L + [0, .215, 0], [.38, .02, .38], "Iron"),
           block(L + [0, -.205, 0], [.32, .04, .32], "Iron"), block(L, [.21, .36, .21], "LampGlass")]
lantern += [block(L + [x * .13, 0, z * .13], [.022, .40, .022], "Iron") for x in (-1, 1) for z in (-1, 1)]
lantern += [block(L + [x * .13, 0, z * .13], [.012 + .25 * abs(z), .012, .012 + .25 * abs(x)], "Iron") for x, z in ((1, 0), (-1, 0), (0, 1), (0, -1))]

for name, nodes in parts.items():
    bits = snow_on([(M, t) for i, M, t in nodes if i == ROOF])
    for i, M, t in nodes:
        P, N, U, F, mat = meshes[i]
        if i == WINDOW and rng.random() < .6:
            mat = "Lit_" + mat
        q = N @ np.linalg.inv(M); q /= np.linalg.norm(q, axis=1)[:, None] + 1e-9
        bits.append((P @ M.T + t, q, U, F[:, ::-1] if np.linalg.det(M) < 0 else F, mat))
    if name == "lamp":
        bits += lantern
    low = np.concatenate([b[0] for b in bits]); lo, hi = low.min(0), low.max(0); centre = np.array([(lo[0]+hi[0])/2, lo[1], (lo[2]+hi[2])/2]) if name != "lamp" else np.zeros(3)
    data, views, accs, prims, mats = b"", [], [], [], []

    def store(arr, typ, comp, target):
        global data
        views.append({"buffer": 0, "byteOffset": len(data), "byteLength": arr.nbytes, "target": target})
        a = {"bufferView": len(views) - 1, "componentType": comp, "count": len(arr) if typ != "SCALAR" else arr.size, "type": typ}
        if typ == "VEC3":
            a["min"], a["max"] = arr.min(0).tolist(), arr.max(0).tolist()
        accs.append(a); data += arr.tobytes(); data += b"\0" * (-len(data) % 4)
        return len(accs) - 1
    for mat in sorted({b[4] for b in bits}):
        sel = [b for b in bits if b[4] == mat]; base = np.cumsum([0] + [len(b[0]) for b in sel])
        P = np.concatenate([b[0] for b in sel]) - centre
        prims.append({"attributes": {"POSITION": store(P.astype("<f4"), "VEC3", 5126, 34962), "NORMAL": store(np.concatenate([b[1] for b in sel]).astype("<f4"), "VEC3", 5126, 34962),
                                     "TEXCOORD_0": store(np.concatenate([b[2] for b in sel]).astype("<f4"), "VEC2", 5126, 34962)},
                      "indices": store(np.concatenate([b[3] + base[k] for k, b in enumerate(sel)]).astype("<u4").ravel(), "SCALAR", 5125, 34963), "material": len(mats)})
        mats.append({"name": mat})
    head = json.dumps({"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0, "name": name}], "meshes": [{"name": name, "primitives": prims}],
                       "materials": mats, "bufferViews": views, "accessors": accs, "buffers": [{"byteLength": len(data)}]}).encode()
    head += b" " * (-len(head) % 4)
    open(HERE + name + ".glb", "wb").write(struct.pack("<III", 0x46546C67, 2, 28 + len(head) + len(data)) + struct.pack("<II", len(head), 0x4E4F534A) + head + struct.pack("<II", len(data), 0x004E4942) + data)
    print(name, "parts", len(nodes), "size m", np.round(hi - lo, 1), "origin", np.round(centre, 2), "tris", sum(len(b[3]) for b in bits), "snow panels", sum(b[4] == SNOW for b in bits))
