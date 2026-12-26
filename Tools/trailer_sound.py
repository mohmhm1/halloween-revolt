"""Music and sounds for the trailer, laid out by trailer_cut.py. Writes Saved/Trailer/music.wav, effects.wav and sound.wav.
Tunes are public domain: "God Rest Ye Merry, Gentlemen" and the "Dies Irae". Sounds under the plays come from what the game really played (Saved/Trailer/plays/<name>.txt)."""
import os, sys, wave
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from make_sounds import *
from trailer_cut import CUT, START as AT, LENGTH, FIGHT, BOSS
PLACE = HERE + "/../Saved/Trailer/"; N = int((LENGTH + .5) * SR)


class Track:
    def __init__(self): self.x = np.zeros((N, 2))
    def add(self, t, y, level=1.0, pan=0.0):
        y = np.asarray(y, float); y = np.stack([y, y], 1) if y.ndim == 1 else y; a = int(t * SR); y = y[max(0, -a):]; a = max(a, 0); y = y[:max(0, N - a)]
        self.x[a:a + len(y)] += y * level * np.array([min(1, 1 - pan), min(1, 1 + pan)])
    def cut(self, t, fade=.03):  # silence from t on
        a, n = int(t * SR), int(fade * SR); self.x[a:a + n] *= np.linspace(1, 0, n)[:, None]; self.x[a + n:] = 0


def load(name):
    with wave.open(OUT + name + ".wav") as w: x = np.frombuffer(w.readframes(-1), "<i2").reshape(-1, w.getnchannels()) / 32768.; r = w.getframerate()
    assert r == SR; return x if x.shape[1] == 2 else x[:, 0]


def at_speed(x, k):
    t = np.arange(int(len(x) / k)) * k; f = lambda c: np.interp(t, np.arange(len(x)), c); return f(x) if x.ndim == 1 else np.stack([f(x[:, 0]), f(x[:, 1])], 1)


unit = lambda x: x / np.abs(x).max()
def boom(s=3.2, low=34):
    t = T(s); y = np.sin(2 * np.pi * np.cumsum(curve(t, [(0, low * 4), (.09, low * 1.6), (s, low * .8)])) / SR) * np.exp(-t / (s * .24))
    crack = shape(noise(s) * np.exp(-t / .09), lambda a, f: 1 / (1 + (f / 1400) ** 2)); return room(np.tanh(1.8 * y) + .55 * unit(crack), 2.6, .5)
def riser(s):  # air and strings climbing into a cut
    t = T(s); y = shape(noise(s), lambda a, f: bell_shape(np.log2(np.maximum(f, 20)), np.log2(200 * 2 ** (4.6 * a / s)), .7)); return unit(y) * (t / s) ** 2.4
def whoomp(s=1.6):  # fire catching
    t = T(s); y = shape(noise(s) * np.minimum(1, t / .05) * np.exp(-t / .38), lambda a, f: bell_shape(np.log2(np.maximum(f, 20)), np.log2(190 + 500 * np.exp(-a / .2)), 1.0)); return unit(y) + .5 * np.sin(2 * np.pi * 48 * t) * np.exp(-t / .3)
def crackle(s, rate=22):
    t = T(s); y = np.zeros(len(t)); 
    for a in np.cumsum(rng.exponential(1 / rate, int(rate * s * 1.4))):
        if a < s - .02: i = int(a * SR); n = int(rng.uniform(.002, .009) * SR); y[i:i + n] += rng.normal(0, rng.uniform(.1, .7), n)[:len(y) - i] * np.linspace(1, 0, n)[:len(y) - i]
    return shape(y, lambda a, f: bell_shape(np.log2(np.maximum(f, 20)), 11, 1.2)) + .25 * unit(shape(noise(s), lambda a, f: bell_shape(np.log2(np.maximum(f, 20)), 7.4, .8)))
def lampout():
    t = T(1.1); hum = sum(np.sin(2 * np.pi * np.cumsum(f * np.exp(-t / .5)) / SR) / k for k, f in ((1, 220), (2, 443), (3, 667))) * np.exp(-t / .16); return room(.5 * hum + .8 * drum(1.1, 60, .4) + .15 * unit(shape(noise(1.1) * np.exp(-t / .02), lambda a, f: (f > 3000) * 1.0)), 1.6, .4)
def drone(s, root="E1", bite=300):
    t = T(s); y = sum(saw(hz(root) * k, s, 5, .008) * g for k, g in ((1, 1), (1.5, .4), (2, .35))); env = np.minimum(1, t / (s * .5)) * np.minimum(1, (s - t) / .25).clip(0); return shape(y * env, lambda a, f: 1 / (1 + (f / (bite * (1 + a / s))) ** 2))


M, E = Track(), Track()
S = lambda k: AT[k]
card1, card2, card3 = [k for k in AT if k.startswith("card")]

# ---- Christmas: a music box that runs down as the camera finds him
t, stop = S("S01_village") + .1, S("S05_wake") + .5; slow = S("S04_post") - .4
for n in CAROL:
    name, _, long = n.partition(":"); long = float(long or 1); k = np.clip((t - slow) / (stop - slow), 0, 1); beat = 60 / 84 * (1 + 1.5 * k ** 1.5)
    if t > stop: break
    if name != "-":
        f = hz(name) * 2 * 2 ** (-.9 * k ** 2 / 12); M.add(t, room(musicbox(f, 3), 2.2, .5), .16 * (1 - .45 * k), .12)
        if k < .7: M.add(t, room(musicbox(f / 2, 2.6), 2.2, .5), .055, -.2)
    t += long * beat
for i, c in enumerate(("Em", "Am", "B", "Em")):
    for n, o in zip(TRIAD[c], "333"): M.add(S("S01_village") + i * 3.2, room(choir(hz(n + o), 3.7), 2.4, .5), .028)
M.add(S(card2) + .2, room(drone(6, "E1", 160), 2, .4), .16)
for k in (card1, card2): E.add(S(k), room(bell(hz("E3"), 4, .4), 2.8, .5), .09)

# ---- the fire catches
w = S("S05_wake") - .4
for a, l in ((1.12, .25), (1.6, .4), (2.1, .3)): E.add(w + a, whoomp(.6), l)
E.add(w + 2.92, whoomp(2.0), .8); E.add(w + 2.95, boom(3.0, 32), .75); E.add(w + 2.9, crackle(S("S06_gone") - w - 2.9), .5)
M.add(w + 1.6, riser(1.35), .22); M.add(w + 3.0, room(drone(S("S08_comes") - w - 3.0 + 1.5, "E1", 220), 2, .3), .3)
E.add(S("S06_gone") + .1, room(bell(hz("F3"), 5, .7), 3, .5), .22); E.add(S("S06_gone") + 1.9, room(bell(hz("E3"), 5, .7), 3, .5), .22)
d = S("S07_dark") - .1
for a, l in ((.55, .35), (1.1, .5), (1.7, .7), (2.35, 1.0)): E.add(d + a, lampout(), .55 * l)
E.add(d + 2.55, load("elfhurt_2"), .3)
z = S("S12_last")  # the last lamp, a broken tune, and somebody behind it
E.add(z + .15, lampout(), .3)
for i, (a, n) in enumerate(((.25, "E5"), (.9, "B5"), (1.5, "A5"))): M.add(z + a, room(musicbox(hz(n) * 2 ** (-.25 * i / 12), 3), 2.4, .6), .24)
E.add(z + 1.95, whoomp(1.4), .85); E.add(z + 2.2, crackle(.9), .4); E.add(z + 2.7, load("swing_2"), .9); E.add(z + 3.05, load("slice_3"), 1.0); E.add(z + 3.1, load("splat_2"), .7)
E.add(S(card3) - .02, boom(3.4, 30), .7); M.add(S(card3), room(bell(hz("E2"), 5, 1), 3, .5), .22)

# ---- he walks
c = S("S08_comes"); go = S("play:fight"); half = .56
for i, a in enumerate(np.arange(c + .15, S("S09_blade") + .1, half)):
    E.add(a, load("step_%d" % (i % 6 + 1)), .35 + .05 * i, .1 if i % 2 else -.1); M.add(a, room(drum(1, 44, .6), 1.2, .25), .22 + .05 * i)
E.add(c + .9, load("elfhurt_4"), .22); E.add(c, crackle(go - c), .22)
for a in np.arange(c, go - .15, half / 4): M.add(a, strings(hz("E2"), .16, 700 + 260 * (a - c)), .05 + .035 * (a - c))
ring = T(2.4); scrape = sum(np.sin(2 * np.pi * f * ring + 2 * np.sin(2 * np.pi * 7 * ring)) * np.exp(-ring * k) for f, k in ((1960, 1.6), (3170, 2.2), (4710, 3), (6400, 4))) * np.minimum(1, ring / .25)
E.add(S("S09_blade") + .85, room(unit(scrape), 1.8, .5), .12); E.add(S("S09_blade") + .25, load("swing_1"), .3); E.add(go - .3, load("heavy_1"), .8); M.add(go - 2.1, riser(2.1), .4)

# ---- the revolt: his tune, on drums and strings
bars = round((S("S10_boss") - go) / FIGHT); beat = FIGHT / 4; f = Track(); boomy, tap, shake = drum(1.0, 52), drum(.5, 98, 1.6), sleigh()
for bar in range(bars):
    r, th, fi = TRIAD[CHORDS[bar]]; b0 = go + bar * FIGHT; big = 1 + .25 * (bar >= 6)
    for k, n in enumerate((r + "2", r + "2", r + "3", r + "2", th + "3", r + "2", fi + "2", r + "2")): f.add(b0 + k * beat / 2, strings(hz(n), .34, 1700), (.42 if k % 2 == 0 else .3) * big)
    f.add(b0, strings(hz(r + "1"), FIGHT, 520, short=False), .34)
    for n in (r + "3", th + "3", fi + "3"): f.add(b0, choir(hz(n), FIGHT * 1.1), .14 * big)
    for b, l in ((0, 1), (1.5, .7), (2, .85), (3.5, .6)): f.add(b0 + b * beat, boomy, .7 * l)
    for b in (1, 3): f.add(b0 + b * beat, tap, .32)
    for k in range(8): f.add(b0 + k * beat / 2, shake, .045 if k % 2 else .08)
    if bar % 2 == 0: E.add(b0, boom(2.2, 38), .34)
    if bar % 2 == 1:
        for k in range(8): f.add(b0 + (2 + k / 4) * beat, tap, .1 + .035 * k)
for a, n, long in tune():
    if a < bars * 4: f.add(go + a * beat, horn(hz(n) / 2, min(long, bars * 4 - a) * beat * .96), .5); f.add(go + a * beat, musicbox(hz(n) * 2, 1.2), .1)
f.cut(S("S10_boss"), .05); fr = np.stack([room(f.x[int((go - .1) * SR):int((S("S10_boss") + .1) * SR), 0], 1.5, .28)[:, e] for e in (0, 1)], 1); M.add(go - .1, fr, .95)

# ---- Santa
s = S("S10_boss"); E.add(s, boom(3.6, 27), .9); M.add(s + .1, room(drone(3.6, "F1", 260), 2, .4), .5)
for i, a in enumerate((.35, 1.35, 2.35, 3.2)): E.add(s + a, load("bossstep_%d" % (i % 4 + 1)), .6 + .12 * i)
E.add(s + .8, load("bosslaugh_1"), .75)
go2 = S("S14_run"); bars2 = int(np.ceil((S("title") - go2) / BOSS - .01)); beat = BOSS / 4; g = Track(); boomy, tap = drum(1.1, 46), drum(.5, 88, 1.7)
for bar in range(bars2):
    r, th, fi = TRIAD[CHORDS[bar]]; b0 = go2 + bar * BOSS
    for k in range(8): g.add(b0 + k * beat / 2, strings(hz((r if k % 4 < 3 else fi) + "1"), .32, 1300), .55 if k % 2 == 0 else .4)
    for n in (r + "2", th + "3", fi + "3"): g.add(b0, choir(hz(n), BOSS * 1.1), .2)
    for b, l in ((0, 1), (.5, .5), (1.5, .8), (2, .9), (3, .6), (3.5, .7)): g.add(b0 + b * beat, boomy, .75 * l)
    for b in (1, 3): g.add(b0 + b * beat, tap, .38)
    g.add(b0, bell(hz(("F", "E", "F", "D", "D")[bar % 5] + "3"), 4, .8), .22)
for a, n, long in tune():
    if a < bars2 * 4: g.add(go2 + a * beat, horn(hz(n) / 4, min(long, bars2 * 4 - a) * beat * .96), .6); g.add(go2 + a * beat, horn(hz(n) / 2, min(long, bars2 * 4 - a) * beat * .96), .25)
g.cut(S("title"), .05); M.add(go2 - .1, room(g.x[int((go2 - .1) * SR):int((S("title") + .1) * SR), 0], 1.7, .3), .8)

# ---- face to face, and after the fight the title
q, ti = S("S11_face"), S("title")
E.add(q, boom(2.4, 30), .6); E.add(q + .1, crackle(go2 - q - .1), .3); M.add(q, room(drone(go2 - q, "E1", 420), 1, .3), .5); M.add(go2 - 1.7, riser(1.7), .5); E.add(q + 1.3, load("bossroar_1"), .5)
for a in (0, .8, 1.6, 2.15, 2.55, 2.8): M.add(q + a, drum(1, 42, .5), .5)
E.add(ti, boom(4.2, 28), 1.0)
for k, (n, long) in enumerate((("F", 1), ("E", 1), ("F", 1), ("D", 2.6))):
    for o, l in (("1", .7), ("2", .9), ("3", 1), ("4", .4)): y = choir(hz(n + o), long * 1.05) * 1.1 + horn(hz(n + o), long * 1.05); M.add(ti + .05 + k * .62, room(y, 2.6, .4), .17 * l)
    M.add(ti + .05 + k * .62, room(bell(hz(n + "3"), 5, .8), 2.6, .4), .16); M.add(ti + .05 + k * .62, drum(1.2, 48), .7)
E.add(ti + .1, crackle(LENGTH - ti - .5, 14), .22); M.add(ti + 2.2, room(drone(6.0, "E1", 200), 2, .4), .3)
for i, (a, n) in enumerate(((2.75, "E5"), (3.37, "B5"), (3.99, "B5"), (4.61, "A5"))): M.add(ti + a, room(musicbox(hz(n) * 2 ** (-.2 * i / 12), 3), 2.4, .6), .24)

# ---- the charge: his boots and Santa's, faster and faster, the blade going up, a roar
for i, a in enumerate(np.arange(go2 + .05, S("S15_charge"), .29)): E.add(a, load("step_%d" % (i % 6 + 1)), .6, -.15)
E.add(go2 + .55, load("swing_3"), .5); E.add(go2, crackle(S("S15_charge") - go2), .3)
for i, a in enumerate(np.arange(S("S15_charge") + .05, S("S16_clash"), .38)): E.add(a, load("bossstep_%d" % (i % 4 + 1)), .9, .15)
E.add(S("S15_charge") + .1, load("bossattack_2"), .9)
for i, a in enumerate((.15, .75, 1.2)): E.add(S("S16_clash") + a, at_speed(load("bossstep_%d" % (i + 1)), .7), .8, .2)
M.add(ti - 2.4, riser(2.4), .6); E.add(ti - .42, load("swing_1"), 1.0)  # both swing, and the title falls on the blow
E.add(ti - .02, load("slice_4"), .5)

# ---- wind under all of the story, and what the game itself played under the plays
air = at_speed(load("wind_1"), 1.0); gust = Track()
for a in np.arange(0, LENGTH, 24): gust.add(a, air[:24 * SR], 1)
level = np.interp(np.arange(N) / SR, *zip(*[(0, 0), (1.2, .28), (S(card2), .34), (S("S05_wake"), .5), (S("S07_dark"), .6), (z + 1.5, .5), (S(card3), .3), (S("S08_comes"), .6), (go, .5), (go + .1, .12), (s - .1, .12), (s + .3, .9), (go2 - .1, .7), (go2 + .1, .3), (ti, .3), (LENGTH - .6, .3), (LENGTH, 0)])); E.x += gust.x * level[:, None]
missing = []
for what, start, long in CUT:
    if not what.startswith("play:"): continue
    path = PLACE + "plays/" + what.split(":")[-1] + ".txt"; under = .62
    if not os.path.exists(path): missing.append(what); continue
    for line in open(path):  # seconds on screen, sound, loudness, speed
        a, name, vol, tone = line.split(); a = float(a)
        if -.3 < a < long: x = at_speed(load(name), float(tone)); n = int((long - a + .25) * SR); x = x[:n].copy(); m = min(len(x), 3000); ramp = np.linspace(1, 0, m); x[-m:] *= ramp if x.ndim == 1 else ramp[:, None]; E.add(AT[what] + a, x, under * float(vol), rng.uniform(-.2, .2))
if missing: print("no game sounds yet for", *missing)


def write(name, x, peak=.89):
    x = x - x.mean(0); x = np.tanh(x * 1.0) if name == "sound" else x; x = x / np.abs(x).max() * peak; n = int(.4 * SR); x[-n:] *= np.linspace(1, 0, n)[:, None]
    with wave.open(PLACE + name + ".wav", "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype("<i2").tobytes())
mix = 1.05 * M.x + E.x; assert np.isfinite(mix).all(); print("loudest before limiting %.2f" % np.abs(mix).max())
write("music", M.x.copy()); write("effects", E.x.copy()); write("sound", mix)
for k, a in AT.items():
    long = [l for w_, _, l in CUT if w_ == k][0]; b = slice(int(a * SR), int((a + long) * SR)); r = lambda x: 20 * np.log10(np.sqrt((x[b] ** 2).mean()) + 1e-6); print("%6.2f %-46s music %4.0f  effects %4.0f dB" % (a, k, r(M.x), r(E.x)))
