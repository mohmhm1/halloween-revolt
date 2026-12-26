"""Fits the generated scarecrow to the Unreal mannequin skeleton: moves it into the skeleton's rest pose and works out
which bones move each point. Writes Art/Generated/hero_rigged.json, plus the textures. Model space: +X its left, +Y up, +Z front."""
import json
import os
import sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from glb_preview import load, render
ART = os.path.join(HERE, "../Art/Generated/")
J = {k: np.array(v[:3]) for k, v in json.load(open(HERE + "/mannequin_joints.json")).items()}
_, P, U, F, images = load(ART + "hero_model.glb")
P = P - [0, P[:, 1].min(), 0] + [0, -1, 0]
SCALE = 98.0
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
to_ue = lambda p: np.stack([p[..., 0], p[..., 2], p[..., 1] + 1], -1) * SCALE + [0, 1, 0]

side = np.where(P[:, 0] >= 0, 1.0, -1.0)
x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
Q = np.stack([x, y, z], -1)  # everything on the left side, mirrored back at the end
SHOULDER, ELBOW, WRIST = np.array([.23, .49, -.074]), np.array([.327, .244, -.036]), np.array([.40, -.065, .024])
HIP, KNEE, ANKLE = np.array([.10, -.04, .01]), np.array([.155, -.505, .015]), np.array([.193, -.877, -.03])

# arm or body?
d1 = ELBOW - SHOULDER; L1 = np.linalg.norm(d1); d1 /= L1
d2 = WRIST - ELBOW; L2 = np.linalg.norm(d2); d2 /= L2
rel = Q - SHOULDER
t1 = rel @ d1
inward = -(rel[:, 0] * -d1[1] + rel[:, 1] * d1[0])
edge = np.interp(-y, [-.24, -.1, 0, .1, .35], [.213, .228, .252, .272, .29])
arm = np.where(y < .22, (x > edge) * 1.0, ss(-.05, .08, t1) * (1 - ss(.095, .125, inward)))
arm *= y > -.45
# Straw cuffs brush against the coat pockets, so tell them apart by colour: straw is pale, the coat is dark
sample = np.asarray(images[0].resize((1024, 1024), Image.BOX))[np.clip((U[:, 1] * 1024).astype(int), 0, 1023), np.clip((U[:, 0] * 1024).astype(int), 0, 1023)] / 255.0
close = (y < .12) & (y > -.45) & (x > .20) & (x < .315)
arm = np.where(close, (sample[:, 1] > .38) & (x > .235), arm) * 1.0
t2 = (Q - ELBOW) @ d2
fore = ss(-.04, .04, t2)
hand = ss(-.02, .02, t2 - L2)

leg = ss(0, .15, -y)
calf = ss(-.05, .05, KNEE[1] - y)
foot = ss(-.03, .03, ANKLE[1] - y)
ball = ss(.06, .11, z) * foot
left = ss(-.035, .035, P[:, 0])

W = {}
def add(name, w): W[name] = W.get(name, 0) + w
for s, sfx in ((1, "_l"), (-1, "_r")):
    m = (side == s) * arm
    add("upperarm" + sfx, m * (1 - fore)); add("lowerarm" + sfx, m * fore * (1 - hand)); add("hand" + sfx, m * fore * hand)
    k = (1 - arm) * leg * (left if s == 1 else 1 - left)
    add("thigh" + sfx, k * (1 - calf)); add("calf" + sfx, k * calf * (1 - foot)); add("foot" + sfx, k * calf * foot * (1 - ball)); add("ball" + sfx, k * calf * foot * ball)
trunk = (1 - arm) * (1 - leg)
head = ss(.575, .61, y)
add("head", trunk * head)
trunk = trunk * (1 - head)
collar = ss(.06, .2, x) * ss(.38, .46, y) * .6
for s, sfx in ((1, "_l"), (-1, "_r")): add("clavicle" + sfx, trunk * collar * (side == s))
trunk = trunk * (1 - collar)
names, heights = ["pelvis", "spine_01", "spine_02", "spine_03", "spine_04", "spine_05"], [-.02, .05, .12, .21, .33, .47]
for i, n in enumerate(names):
    add(n, trunk * np.interp(y, heights, np.eye(len(names))[i]))

def limb(a, b, A, B):
    """Moves a limb so that a->b lands on A->B, keeping its thickness"""
    a, b = to_ue(a), to_ue(b)
    u, v = b - a, B - A
    lu, lv = np.linalg.norm(u), np.linalg.norm(v); u, v = u / lu, v / lv
    c = np.cross(u, v); K = np.array([[0, -c[2], c[1]], [c[2], 0, -c[0]], [-c[1], c[0], 0]])
    R = np.eye(3) + K + K @ K / (1 + u @ v)
    M = R @ (np.eye(3) + (lv / lu - 1) * np.outer(u, u))
    return M, A - M @ a

fits = {}
for s, sfx in ((1, "_l"), (-1, "_r")):
    m = np.array([s, 1, 1])
    fits["upperarm" + sfx] = limb(SHOULDER * m, ELBOW * m, J["upperarm" + sfx], J["lowerarm" + sfx])
    fits["lowerarm" + sfx] = limb(ELBOW * m, WRIST * m, J["lowerarm" + sfx], J["hand" + sfx])
    M, _ = fits["lowerarm" + sfx]; R, _, Vt = np.linalg.svd(M)[0], 0, np.linalg.svd(M)[2]; R = R @ Vt
    fits["hand" + sfx] = (R, J["hand" + sfx] - R @ to_ue(WRIST * m))
    fits["thigh" + sfx] = limb(HIP * m, KNEE * m, J["thigh" + sfx], J["calf" + sfx])
    fits["calf" + sfx] = limb(KNEE * m, ANKLE * m, J["calf" + sfx], J["foot" + sfx])
    shift = J["foot" + sfx] - to_ue(ANKLE * m)
    fits["foot" + sfx] = fits["ball" + sfx] = (np.eye(3), shift)
base = to_ue(P)
total = sum(W.values())
out = np.zeros_like(base)
for n, w in W.items():
    M, o = fits.get(n, (np.eye(3), np.zeros(3)))
    out += (w / total)[:, None] * (base @ M.T + o)
out[:, 2] -= np.percentile(out[:, 2], .05)

order = sorted(W)
weights = np.stack([W[n] / total for n in order], 1)
top = np.argsort(-weights, 1)[:, :4]
val = np.take_along_axis(weights, top, 1); val /= val.sum(1, keepdims=True)
json.dump({"points": out.round(4).tolist(), "uv": U.round(6).tolist(), "tris": F.tolist(), "bones": order, "index": top.tolist(), "weight": val.round(4).tolist()},
          open(ART + "hero_rigged.json", "w"))

albedo = images[0].resize((2048, 2048), Image.LANCZOS); albedo.save(ART + "hero_color.png")
images[1].resize((2048, 2048), Image.LANCZOS).save(ART + "hero_roughness.png")
a = np.asarray(albedo) / 255.0
glow = ss(.80, .92, a[..., 0]) * ss(.42, .62, a[..., 1]) * ss(.35, .6, a[..., 0] - a[..., 2])
Image.fromarray((glow * 255).astype("u1")).save(ART + "hero_glow.png")
print("points", len(out), "height", out[:, 2].max().round(), "glow share", glow.mean().round(4))

if len(sys.argv) > 1:
    colours = np.random.default_rng(4).random((len(order), 3))
    tint = Image.fromarray((np.repeat(colours[None], 4, 0) * 255).astype("u1"))
    sheet = Image.new("RGB", (2800, 700))
    mid, span = np.array([0, 0, 97.]), 205
    sheet.paste(render(out, U, F, albedo, [1, 0, 0], [0, 0, 1], mid=mid, span=span), (0, 0))
    sheet.paste(render(out, U, F, albedo, [0, -1, 0], [0, 0, 1], mid=mid, span=span), (700, 0))
    uv = np.stack([(np.argmax(weights, 1) + .5) / len(order), np.full(len(out), .5)], -1)
    face = np.argmax(weights[F].sum(1), 1)
    sheet.paste(render(out, uv, F, tint, [1, 0, 0], [0, 0, 1], mid=mid, span=span), (1400, 0))
    sheet.paste(render(out, U, F, Image.fromarray((glow * 255).astype("u1")).convert("RGB"), [1, 0, 0], [0, 0, 1], mid=mid, span=span), (2100, 0))
    sheet.save(sys.argv[1])
