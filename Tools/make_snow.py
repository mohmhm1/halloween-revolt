"""Draws the boot stamp for footprints: red = how deep, green = snow pushed up round it, alpha = where the stamp counts. Writes Art/Generated/boot.png
The picture is 1.6 boot lengths long and 0.8 wide, toe to the right, right foot (RevoltSnow.cpp mirrors it for the left)."""
import os
import numpy as np
from PIL import Image

W, H = 512, 256
x, y = np.meshgrid((np.arange(W) + .5) / W * 1.6 - .8, (np.arange(H) + .5) / H * .8 - .4)   # in boot lengths, middle of the boot at 0
ss = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))
rng = np.random.default_rng(5)


def noise(n):
    g = np.asarray(Image.fromarray(rng.random((n // 2 + 2, n + 2)).astype("f4")).resize((W, H), Image.BICUBIC)); return g - .5


wob = noise(10) * .025 + noise(36) * .008
# the outline: a rounded sole that swells at the ball and narrows at the arch, bent a little inward
bend = -.030 * np.cos((x - .05) * 4.2) + .02
disc = lambda cx, cy, rx, ry: (np.hypot((x - cx) / rx, (y - bend - cy) / ry) - 1) * min(rx, ry)
melt = lambda a, b, k: -np.log(np.exp(-a / k) + np.exp(-b / k)) * k
out = melt(melt(disc(-.335, 0, .165, .125), disc(.21, .005, .29, .168), .035), disc(-.08, .012, .25, .098), .03) + wob   # below 0 inside: heel, ball and toes, arch
sole = 1 - ss(-.035, .02, out)
arch = np.exp(-((x + .1) / .08) ** 2)
tread = .5 + .5 * np.sin(x * 62)
depth = sole * (.86 - .22 * arch + .10 * ss(.05, .4, x) + .06 * tread * (1 - arch) + noise(30) * .10)
rim = np.exp(-((out - .055) / .045) ** 2) * (.62 + noise(18) * 1.1 + .35 * ss(.1, -.5, x)).clip(0, 1) * (1 - sole)
crumbs = (noise(90) > .30) * np.exp(-((out - .13) / .06) ** 2) * .5
rim = np.maximum(rim, crumbs * (1 - sole))
alpha = 1 - ss(.10, .21, out)
alpha *= ss(.80, .72, np.abs(x)) * ss(.40, .35, np.abs(y))   # nothing at the picture's edge
Image.fromarray((np.stack([depth, rim, depth * 0, alpha], -1).clip(0, 1) * 255).astype("u1"), "RGBA").save(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "../Art/Generated/boot.png"))
