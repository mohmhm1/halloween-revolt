"""Paints the scythe: old wood for the handle, rusted steel with a honed edge for the blade. Writes Art/Generated/scythe_{wood,steel}_{color,rough,normal}.png"""
import os
import numpy as np
from PIL import Image
ART = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../Art/Generated/scythe_")
rng = np.random.default_rng(31); ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def noise(h, w, down, across, power=1.6):
    """Cloudy noise that repeats at the borders; larger numbers make finer detail that way"""
    fy, fx = np.fft.fftfreq(h) * h / down, np.fft.fftfreq(w) * w / across; r = np.hypot(fy[:, None], fx[None]); r[0, 0] = 1e9
    n = np.fft.ifft2(np.fft.fft2(rng.normal(size=(h, w))) / (1 + r ** power)).real; n = (n - n.mean()) / n.std(); return np.clip(.5 + n / 5, 0, 1)
def save(name, colour, rough, metal, height, deep):
    Image.fromarray((np.clip(colour, 0, 1) ** (1 / 2.2) * 255).astype("u1")).save(ART + name + "_color.png")
    Image.fromarray((np.clip(np.stack([rough, metal, rough * 0], -1), 0, 1) * 255).astype("u1")).save(ART + name + "_rough.png")
    gx, gy = np.roll(height, -1, 1) - np.roll(height, 1, 1), np.roll(height, -1, 0) - np.roll(height, 1, 0)
    n = np.stack([-gx * deep, -gy * deep, np.ones_like(gx)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True); Image.fromarray(((n * .5 + .5) * 255).astype("u1")).save(ART + name + "_normal.png")
mix = lambda a, b, t: np.array(a) * (1 - t[..., None]) + np.array(b) * t[..., None]
# wood: the grain runs along V
grain, broad, blot = noise(1024, 512, 3, 60, 1.2), noise(1024, 512, 1.2, 9), noise(1024, 512, 5, 5)
crack = ss(.32, .2, noise(1024, 512, 2, 26, 2.0)); c = mix((.055, .03, .016), (.21, .125, .065), ss(.2, .85, grain * .65 + broad * .35)); c = mix(c, (.16, .135, .11), ss(.5, .8, blot) * .6) * (1 - .8 * crack[..., None])
save("wood", c, .72 + .2 * grain - .12 * ss(.5, .8, broad), grain * 0, grain * .5 + broad * .3 - crack, 7)
# steel: U runs along the blade, V from its back to its edge
h, w = 512, 2048; v = np.linspace(0, 1, h)[:, None] * np.ones((1, w)); u = np.linspace(0, 1, w)[None] * np.ones((h, 1))
rust, fine, line, pit = noise(h, w, 4, 14), noise(h, w, 30, 100, 1.2), noise(h, w, 90, 5, 1.0), noise(h, w, 40, 130, 1.4)
r = ss(.53, .72, rust * .8 + fine * .3 + .16 * (1 - v) - .10 * u) * (1 - .8 * ss(.72, .9, v)); hone = ss(.86, .92, v + (fine - .5) * .04)
c = mix((.20, .205, .215), (.33, .335, .35), line); c = mix(c, (.13, .048, .018), r * .9); c = mix(c, (.07, .03, .015), r * ss(.5, .7, pit)); c = mix(c, (.62, .64, .67), hone * (1 - .3 * r))
save("steel", c, np.clip(.36 + .16 * line + .42 * r - .16 * hone, .16, .95), 1 - r * .85, fine * .3 * r - ss(.6, .75, pit) * r + line * .08, 5)
