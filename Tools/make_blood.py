"""Draws the blood shapes: eight splats in one picture, saved to Art/Generated/blood_splats.png. Run with plain python3, then import_blood.py in Unreal.
Red = how much blood lies there (thin at the soaked edge, thick in the middle). Green = fine noise that breaks up the spatter on bodies."""
import os
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
rng = np.random.default_rng(31)
N = 512
Y, X = np.mgrid[0:N, 0:N] / N * 2 - 1


def smooth(n, beta):
    f = np.hypot(np.fft.fftfreq(n)[:, None], np.fft.fftfreq(n)[None]); f[0, 0] = 1
    x = np.fft.ifft2(np.fft.fft2(rng.normal(size=(n, n))) * f ** -beta).real
    return (x - x.mean()) / x.std()


def drop(h, x, y, r, stretch=1.0, angle=0.0):
    c, s = np.cos(angle), np.sin(angle); u, v = (X - x) * c + (Y - y) * s, -(X - x) * s + (Y - y) * c
    np.maximum(h, 1.25 - np.hypot(u / (r * stretch), v / r), out=h)


def splat(kind):
    """0-2 burst from a hit straight down, 3-5 flung along +X, 6-7 a pool"""
    global X, Y
    flat = X, Y; w = .035 if kind < 6 else .16
    X, Y = X + w * smooth(N, 1.9), Y + w * smooth(N, 1.9)
    h = np.full((N, N), -1.0)
    if kind < 3:
        for _ in range(7): drop(h, *rng.normal(0, .07, 2), rng.uniform(.07, .17), rng.uniform(1, 1.6), rng.uniform(0, 3))
        for _ in range(230):
            a, d = rng.uniform(0, 2 * np.pi), .12 + rng.gamma(1.5, .14)
            if d < .9: drop(h, d * np.cos(a), d * np.sin(a), rng.lognormal(-4.1, .55) * (1.25 - d), rng.uniform(1, 2.6), a)
        for a in rng.uniform(0, 2 * np.pi, 5):
            far = rng.uniform(.25, .5)
            for t in np.linspace(.1, far, 14): drop(h, t * np.cos(a), t * np.sin(a), .035 * (1.15 - t / far) + .004, 1.5, a)
    elif kind < 6:
        for _ in range(260):
            t = rng.beta(1.1, 1.9); y = rng.normal(0, .05 + .2 * t); x = -.8 + 1.65 * t
            drop(h, x, y, min(.05, rng.lognormal(-4.0, .6) * (1.35 - t)), rng.uniform(1.5, 5.5), y / (t + .5) * .8)
        for _ in range(5): drop(h, rng.uniform(-.7, -.4), rng.normal(0, .05), rng.uniform(.03, .09), rng.uniform(1.4, 2.4), 0)
    else:
        drop(h, 0, 0, .36)
        for _ in range(9): drop(h, *rng.uniform(-.3, .3, 2), rng.uniform(.12, .3))
        for _ in range(30): a = rng.uniform(0, 7); drop(h, .75 * np.cos(a) * rng.uniform(.7, 1), .75 * np.sin(a) * rng.uniform(.7, 1), rng.uniform(.006, .02))
    X, Y = flat
    h += .1 * smooth(N, 1.5) * (h > -.9)
    edge = np.clip((.96 - np.maximum(abs(X), abs(Y))) * 9, 0, 1)
    return np.clip(h / (.6 if kind < 6 else .45), 0, 1) ** .9 * edge


tiles = [splat(k) for k in range(8)]
red = np.vstack([np.hstack(tiles[:4]), np.hstack(tiles[4:])])
grain = smooth(1024, 1.35); grain = np.clip(.5 + grain * .2, 0, 1); grain = np.hstack([grain, grain])
out = np.dstack([red, grain, np.zeros_like(red)])
Image.fromarray((out * 255).astype(np.uint8)).save(HERE + "/../Art/Generated/blood_splats.png")
