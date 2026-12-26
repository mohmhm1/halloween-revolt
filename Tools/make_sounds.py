"""Makes every sound in the game from scratch into Art/Sound/<name>_<take>.wav. Then run Tools/import_sounds.py in the open editor.
The voices start from three recordings that ship with Unreal (Art/SoundSource).
To use another real recording instead, save it over the .wav with the same name and import again.
The tunes are public domain: "God Rest Ye Merry, Gentlemen", the "Dies Irae" chant and "Joy to the World"."""
import os
import sys
import wave
import numpy as np

SR = 48000
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../Art/Sound/")
rng = np.random.default_rng(31)
SPEED = (1.5, 1.25, 1.8)  # how much faster than each actor recording the elves speak: all land near the same pitch
T = lambda s: np.arange(int(s * SR)) / SR
noise = lambda s: rng.standard_normal(int(s * SR))
curve = lambda t, pts: np.interp(t, *zip(*pts))
bell_shape = lambda x, c, w: np.exp(-.5 * ((x - c) / w) ** 2)


def shape(x, gain, n=1024, loop=False):
    """Filters x with a response that moves in time: gain(seconds[:, None], hertz[None]) -> loudness"""
    hop, win = n // 4, np.hanning(n + 1)[:n]
    pad = np.concatenate([x[-n:], x, x[:n]]) if loop else np.concatenate([np.zeros(n), x, np.zeros(n)])
    starts = np.arange(0, len(pad) - n, hop)
    frames = np.fft.rfft(pad[starts[:, None] + np.arange(n)] * win, axis=1)
    t = (starts - n / 2) / SR
    if loop: t = t % (len(x) / SR)
    y = np.fft.irfft(frames * gain(t[:, None], np.fft.rfftfreq(n, 1 / SR)[None]), n, axis=1) * win
    out = np.zeros(len(pad)); np.add.at(out, starts[:, None] + np.arange(n), y)
    return out[n:n + len(x)] / 1.5


def room(x, seconds, wet, dark=4000, loop=False):
    """Echo of a cold open square, a little different in each ear"""
    t = T(seconds * 1.3); both = []
    for _ in range(2):
        tail = shape(rng.standard_normal(len(t)), lambda s, f: 10 ** (-3 * s / seconds * (1 + f / 6000)) / (1 + (f / dark) ** 2) * (f > 90))
        tail /= np.sqrt((tail ** 2).sum())
        if loop:
            m = len(x); k = np.zeros(m); k[:min(m, len(tail))] = tail[:m]
            y = np.fft.irfft(np.fft.rfft(x) * np.fft.rfft(k), m); dry = x
        else:
            m = len(x) + len(tail); y = np.fft.irfft(np.fft.rfft(x, m) * np.fft.rfft(tail, m), m); dry = np.pad(x, (0, len(tail)))
        both.append(dry + wet * y)
    return np.stack(both, 1)


def save(name, take, x, peak=.8, loop=False):
    x = np.asarray(x, float)
    assert np.isfinite(x).all(), name
    x = x - x.mean(0)
    if not loop:
        n = min(len(x), 900); ramp = np.linspace(1, 0, n); x[-n:] *= ramp if x.ndim == 1 else ramp[:, None]
    x = np.tanh(x / np.abs(x).max() * 1.15) / np.tanh(1.15) * peak
    with wave.open(f"{OUT}{name}_{take}.wav", "wb") as w:
        w.setnchannels(x.ndim if x.ndim == 1 else 2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype("<i2").tobytes())
    print(f"{name}_{take} {len(x) / SR:.2f}s loudness {20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-9):.0f} dB")


# ---- the scythe, the snow
def crunch(s, size, dark):
    """Snow packing under a boot: hundreds of tiny breaks in two pushes, heel then toe, over a soft thud"""
    t = T(s); press = bell_shape(t, .045, .022) + .75 * bell_shape(t, .135 * size, .035)
    grains = (rng.random(len(t)) < .05 * press) * rng.exponential(1, len(t)) * rng.choice([-1, 1], len(t))
    body = shape(grains, lambda a, f: bell_shape(np.log2(np.maximum(f, 20)), np.log2(2300 * dark), 1.0)) * 3 + shape(noise(s) * press, lambda a, f: bell_shape(np.log2(np.maximum(f, 20)), np.log2(1100 * dark), .8)) * .5
    return body / np.abs(body).max() + .5 * np.sin(2 * np.pi * np.cumsum(curve(t, [(0, 120), (.12, 60)])) / SR) * np.exp(-t / .03) * size * .55


def swish(s, peak, low, high, ring):
    t = T(s)
    centre = lambda a: low + (high - low) * bell_shape(a, peak, s * .13)
    air = shape(noise(s), lambda a, f: bell_shape(np.log2(np.maximum(f, 20)), np.log2(centre(a)), .55) * bell_shape(a, peak, s * .12) + .12 * (f > 3000) * bell_shape(a, peak, s * .07))
    air /= np.abs(air).max()
    late = np.maximum(t - peak, 0)
    steel = sum(np.sin(2 * np.pi * f * rng.uniform(.98, 1.02) * t) * np.exp(-late * d) for f, d in ((2310, 9), (3740, 12), (5480, 16), (7900, 22))) * (t > peak * .7) * np.minimum(1, np.maximum(t - peak * .7, 0) / .03)
    return air + ring * steel


def cut(s=.42):
    t = T(s)
    bite = shape(noise(s) * np.exp(-t / .016), lambda a, f: (f > 1500) * 1.0 / (1 + (f / 9000) ** 4))
    wet = shape(noise(s) * np.exp(-t / .07) * (1 + .9 * np.sin(2 * np.pi * rng.uniform(35, 60) * t + 5 * np.sin(2 * np.pi * 11 * t))), lambda a, f: bell_shape(np.log2(np.maximum(f, 20)), np.log2(curve(a, [(0, 1500), (.2, 420)])), .7))
    thud = np.sin(2 * np.pi * np.cumsum(curve(t, [(0, 170), (.05, 75), (.4, 48)])) / SR) * np.exp(-t / .07)
    n = lambda x: x / np.abs(x).max()
    return .75 * n(bite) + .8 * n(wet) + .9 * thud


# ---- voices: a buzzing throat shaped by a moving mouth
VOWELS = {"a": (800, 1250, 2700), "e": (530, 1850, 2600), "i": (300, 2300, 3000), "o": (520, 900, 2500), "u": (330, 850, 2400), "A": (650, 1080, 2500)}


def voice(s, pitch, mouth, loud, size=1.0, rough=.3, breath=.12, whisper=()):
    """pitch, loud and breaths are (second, value) points; mouth is (second, vowel) points; size below 1 is a smaller throat"""
    t = T(s)
    drift = shape(noise(s), lambda a, f: (f < 45) * 1.0, n=4096); drift /= np.abs(drift).max() + 1e-9
    f0 = curve(t, pitch) * (1 + .05 * drift + .02 * np.sin(2 * np.pi * 6 * t))
    phase = np.cumsum(f0) / SR
    p = phase % 1
    buzz = np.where(p < .6, np.sin(np.pi * p / .6) ** 2, 0); buzz = np.diff(buzz, prepend=0) * 60
    buzz *= 1 + rough * np.sin(np.pi * phase * 1.0) + rough * .6 * rng.uniform(-1, 1, 1 + int(phase[-1]) + 2)[phase.astype(int)]
    env = curve(t, loud)
    air = noise(s) * (breath * env + (curve(t, whisper) if whisper else 0))
    F = [[(a, VOWELS[v][k] / size) for a, v in mouth] for k in range(3)]
    def tract(a, f):
        g = 0
        for k, (width, level) in enumerate(((95, 1), (130, .62), (210, .32))):
            c = curve(a, F[k]); g = g + level / (1 + ((f - c) / width) ** 2)
        return g + .05 / (1 + ((f - 3900 / size) / 500) ** 2) + .004
    y = shape(np.tanh(buzz * env * 1.5) + air * .8, tract, n=768)
    return y / np.abs(y).max()


# ---- instruments
def bell(hz, s, bright=1.0, hum=1.0):
    t = T(s)
    parts = ((.5, .5 * hum, .9), (1, 1, 1), (1.19, .7, 1.4), (1.5, .4, 1.7), (2, .75, 2), (2.51, .35 * bright, 3), (2.98, .3 * bright, 3.6), (4.07, .25 * bright, 5), (5.43, .15 * bright, 7), (6.8, .1 * bright, 9))
    y = sum(a * np.sin(2 * np.pi * hz * r * rng.uniform(.999, 1.001) * t + rng.uniform(0, 6)) * np.exp(-t * d * 3.2 / s) for r, a, d in parts)
    return y * np.minimum(1, t / .002)


def musicbox(hz, s=2.4):
    t = T(s)
    return sum(a * np.sin(2 * np.pi * hz * r * t) * np.exp(-t * d) for r, a, d in ((1, 1, 2.6), (2.002, .28, 5), (3.98, .3, 9), (6.3, .16, 18), (9.1, .06, 30))) * np.minimum(1, t / .0015)


def saw(hz, s, voices=3, spread=.006):
    t = T(s); return sum(2 * ((hz * (1 + spread * (k - (voices - 1) / 2)) * t + rng.random()) % 1) - 1 for k in range(voices)) / voices


def strings(hz, s, cut_hz=1400, short=True):
    x = saw(hz, s, 4); t = T(s)
    env = np.minimum(1, t / .012) * (np.exp(-t / (.33 * s)) if short else np.minimum(1, (s - t) / .1).clip(0))
    return shape(x * env, lambda a, f: 1 / (1 + (f / cut_hz) ** 3) * (f > hz * .5))


def horn(hz, s):
    t = T(s); swell = np.minimum(1, t / .07) * np.minimum(1, (s - t) / .08).clip(0) * (.75 + .25 * np.sin(np.pi * t / s))
    return shape(saw(hz, s, 3, .004) * swell, lambda a, f: 1 / (1 + (f / (hz * 3.4)) ** 2.6))


def choir(hz, s):
    t = T(s); env = np.minimum(1, t / .4) * np.minimum(1, (s - t) / .4).clip(0)
    x = saw(hz, s, 5, .009) * env
    return shape(x, lambda a, f: sum(l / (1 + ((f - c) / w) ** 2) for c, w, l in ((640, 110, 1), (1050, 130, .5), (2600, 250, .12))))


def drum(s=.9, hz=62, hit=1.0):
    t = T(s); y = np.sin(2 * np.pi * np.cumsum(hz * (1 + 1.1 * np.exp(-t / .03))) / SR) * np.exp(-t / .2)
    skin = shape(noise(s) * np.exp(-t / .022), lambda a, f: 1 / (1 + (f / 1800) ** 2)); return y + .45 * hit * skin / np.abs(skin).max()


def sleigh(s=.16):
    t = T(s); x = shape(noise(s), lambda a, f: (f > 5200) * 1.0) * np.exp(-t / .035)
    return x / np.abs(x).max() + .3 * sum(np.sin(2 * np.pi * f * t) for f in (6120, 7430, 8870)) * np.exp(-t / .05)


NOTE = {n: i for i, n in enumerate(("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"))}
hz = lambda n: 440 * 2 ** ((NOTE[n[:-1]] + 12 * int(n[-1]) - 57) / 12)
CAROL = ("E4 B4 B4 A4 G4 F#4 E4 D4 E4 F#4 G4 A4 B4:3 E4 E4 B4 B4 A4 G4 F#4 E4 D4 E4 F#4 G4 A4 B4:3 B4 C5 A4 B4 C5 D5 E5 B4 A4 G4 E4 F#4 G4 A4:3 G4:.5 A4:.5 "
         "B4:2 C5 B4 B4 A4 G4 F#4 E4:2 G4:.5 F#4:.5 E4 A4:2 G4 A4 B4 C5 D5 E5 B4 A4 G4 F#4 E4:4 -:3 E4").split()
CHORDS = "Em Em Am B Em Em Am B Am G Em D G Em C D G B Em Em".split()
TRIAD = {"Em": ("E", "G", "B"), "Am": ("A", "C", "E"), "B": ("B", "D#", "F#"), "G": ("G", "B", "D"), "D": ("D", "F#", "A"), "C": ("C", "E", "G")}


def tune():
    at = 0
    for n in CAROL:
        name, _, length = n.partition(":"); length = float(length or 1)
        if name != "-": yield at, name, length
        at += length
    assert at == 80, at


class Score:
    """A loop: anything ringing past the end carries on at the start"""
    def __init__(self, beats, bpm): self.beat = 60 / bpm; self.x = np.zeros(int(round(beats * self.beat * SR)))
    def add(self, beat, sound, level): np.add.at(self.x, (int(beat * self.beat * SR) + np.arange(len(sound))) % len(self.x), sound * level)


def title_music():
    m = Score(80, 76)
    for at, n, length in tune():
        m.add(at + rng.uniform(-.012, .018), musicbox(hz(n) * 2 * 2 ** (rng.uniform(-9, 9) / 1200), 3), .5)
    for bar, c in enumerate(CHORDS):
        r, th, f = TRIAD[c]
        for k, n in enumerate((r + "3", f + "3", th + "4", f + "3")): m.add(bar * 4 + k, musicbox(hz(n), 2.5), .13)
        for n in (r + "2", f + "2", th + "3"): m.add(bar * 4, choir(hz(n), 4.6 * m.beat), .17)
        if bar % 4 == 0: m.add(bar * 4, bell(hz(r + "2"), 6, .5), .16)
    return room(m.x, 3.2, .5, 3500, loop=True)


def fight_music():
    m = Score(80, 140)
    boom, tap, shake = drum(1.0, 55), drum(.5, 98, 1.6), sleigh()
    for bar, c in enumerate(CHORDS):
        r, th, f = TRIAD[c]
        for k, n in enumerate((r + "2", r + "2", r + "3", r + "2", th + "3", r + "2", f + "2", r + "2")):
            m.add(bar * 4 + k / 2, strings(hz(n), .34, 1500), .42 if k % 2 == 0 else .3)
        m.add(bar * 4, strings(hz(r + "1"), 4 * m.beat, 500, short=False), .3)
        for n in (r + "3", th + "3", f + "3"): m.add(bar * 4, choir(hz(n), 4.4 * m.beat), .13)
        for b, l in ((0, 1), (1.5, .7), (2, .85), (3.5, .6)): m.add(bar * 4 + b, boom, .62 * l)
        for b in (1, 3): m.add(bar * 4 + b, tap, .3)
        if bar % 4 == 3:
            for k in range(8): m.add(bar * 4 + 2 + k / 4, tap, .1 + .035 * k)
        for k in range(8): m.add(bar * 4 + k / 2, shake, .05 if k % 2 else .085)
    for at, n, length in tune():
        m.add(at, horn(hz(n) / 2, length * m.beat * .96), .5); m.add(at, musicbox(hz(n) * 2, 1.2), .1)
    return room(m.x, 1.5, .28, 4000, loop=True)


def wind(s=26):
    out = []
    w = lambda a, k, p: np.sin(2 * np.pi * k * a / s + p)
    for ear in range(2):
        p = ear * .7
        def gust(a, f):
            swell = .55 + .28 * w(a, 2, p) + .17 * w(a, 5, 1 + p)
            low = bell_shape(np.log2(np.maximum(f, 20)), np.log2(230 + 120 * swell), 1.1)
            howl = bell_shape(f, 520 + 170 * w(a, 3, 2) + 70 * w(a, 7, p), 38) * np.maximum(0, w(a, 2, p) + .2 * w(a, 5, 0)) * .9
            return swell * (low + howl + .05 * bell_shape(np.log2(np.maximum(f, 20)), 12, .8))
        out.append(shape(noise(s), gust, n=4096, loop=True))
    return np.stack(out, 1)


def recording(i):
    """One of the three actor recordings that ship with Unreal, at this file's sample rate"""
    with wave.open(f"{OUT}../SoundSource/HoffmanEfforts_PainMedium_0{i}.wav") as w:
        x, sr = np.frombuffer(w.readframes(-1), "<i2") / 32768, w.getframerate()
    x = np.interp(np.arange(int(len(x) * SR / sr)) * sr / SR, np.arange(len(x)), x)
    loud = np.sqrt(np.convolve(x ** 2, np.ones(960) / 960, "same")); keep = np.flatnonzero(loud > .06 * loud.max())
    return x[keep[0]:keep[-1]] / np.abs(x).max()


def tape(x, speed):
    """Plays a recording at a changing speed. Faster is a smaller throat, slower a bigger one. speed is (share of the recording, speed) points"""
    rate = np.interp(np.arange(len(x)) / len(x), *zip(*speed)); at = np.cumsum(1 / rate)
    return np.interp(np.arange(int(at[-1])), at, x)


def stretch(x, by):
    """Longer or shorter at the same pitch: overlapping pieces, each slid to where it fits the last one best"""
    n, hop, seek = 1440, 720, 360; win = np.hanning(n); out = np.zeros(int(len(x) * by) + 2 * n); x = np.pad(x, (seek, n + 2 * seek + hop)); last = None
    for k in range(int(len(out) / hop) - 2):
        at = int(k * hop / by) + seek
        if at + n + seek + hop >= len(x): break
        if last is not None: at += int(np.argmax(np.correlate(x[at - seek:at + seek + n], x[last + hop:last + hop + n], "valid"))) - seek
        out[k * hop:k * hop + n] += x[at:at + n] * win; last = at
    return out[:np.flatnonzero(np.abs(out) > 1e-3)[-1]]


def real_voices():
    u = rng.uniform; talk = [recording(i) for i in (1, 2, 3)]; pick = lambda k: talk[k % 3]; fast = lambda k: SPEED[k % 3]
    least = lambda x, s: stretch(x, max(1, s * SR / len(x)))  # short cries get at least s seconds
    soft = lambda x: x * np.minimum(1, np.arange(len(x)) / 200)
    for i in range(1, 6): s = fast(i) * u(.95, 1.12); save("elfhurt", i, soft(least(tape(pick(i), [(0, s), (.2, s * 1.1), (1, s * .8)]), .42)), .55)
    for i in range(1, 6):
        s = fast(i + 1) * u(.82, .95); x = least(tape(pick(i + 1), [(0, s * .8), (.35, s * 1.25), (1, s)]), .4); save("elfattack", i, soft(x[:int(.45 * SR)]), .6)
    for i in range(1, 6):
        s = fast(i + 2) * u(.95, 1.1); x = stretch(tape(pick(i + 2), [(0, s), (.15, s * 1.15), (1, s * .5)]), 1.9); save("elfdie", i, room(soft(x), .5, .15), .65)
    for i in range(1, 5):
        s = fast(i) * u(1.0, 1.15); x = tape(pick(i), [(0, s), (1, s)]); loud = np.convolve(np.abs(x), np.ones(2000), "same"); mid = int(np.argmax(loud)); n = int(.1 * SR)
        ha = x[max(0, mid - n // 2):][:n]; y = np.zeros(int(1.1 * SR)); at = 0.0
        for k in range(int(rng.integers(3, 6))):
            h = tape(ha, [(0, 1.12 - .06 * k), (1, .95 - .06 * k)]); h = h * np.hanning(len(h)) ** .5 * (1 - .13 * k); p = int(at * SR); y[p:p + len(h)] += h; at += u(.135, .165)
        save("elfgiggle", i, y[:int((at + .08) * SR)], .5)
    for i in range(1, 4):
        x = tape(pick(i), [(0, .46 * fast(i)), (1, .36 * fast(i))]); c = crunch(len(x) / SR, 1, .6)[:len(x)]; save("herohurt", i, soft(x) + .3 * np.pad(c, (0, len(x) - len(c))), .75)
    save("herodie", 1, room(soft(stretch(tape(pick(2), [(0, .55), (.3, .48), (1, .28)]), 1.7)), 1.8, .4))


def boss_sounds():
    """Santa: the same recordings played far slower, for a huge throat, over deep thuds"""
    u = rng.uniform; talk = [recording(i) for i in (1, 2, 3)]; deep = lambda k: SPEED[k % 3] * .36
    soft = lambda x: x * np.minimum(1, np.arange(len(x)) / 300)
    def thud(s, low, grit):
        t = T(s); y = np.sin(2 * np.pi * np.cumsum(curve(t, [(0, low * 3), (.07, low * 1.3), (s, low)])) / SR) * np.exp(-t / (s * .22))
        return y + grit * crunch(s, 1, .45)
    for i in range(1, 5): save("bossstep", i, thud(.7, u(34, 42), .5), .75)
    x = thud(2.2, 30, .8); t = T(2.2); fall = shape(noise(2.2) * np.exp(-t / .45), lambda a, f: 1 / (1 + (f / 900) ** 2)); save("slam", 1, room(x + .6 * fall / np.abs(fall).max(), 1.6, .35), .9)
    for i in range(1, 4): save("bossattack", i, soft(tape(talk[i % 3], [(0, deep(i) * 1.1), (.3, deep(i) * 1.25), (1, deep(i) * .9)])) , .8)
    for i in range(1, 4): save("bosshurt", i, soft(tape(talk[(i + 1) % 3], [(0, deep(i + 1) * 1.3), (1, deep(i + 1))]))[:int(.7 * SR)], .65)
    for i in range(1, 3): save("bossroar", i, room(soft(stretch(tape(talk[i % 3], [(0, deep(i) * .8), (.35, deep(i) * 1.15), (1, deep(i) * .6)]), 1.8)), 2, .4), .85)
    save("bossdie", 1, room(soft(stretch(tape(talk[1], [(0, deep(1) * 1.1), (.3, deep(1) * .9), (1, deep(1) * .4)]), 2.2)), 2.4, .5), .85)
    # ho, ho, ho: one loud beat of a recording, slowed and dropped in pitch each time
    x = tape(talk[2], [(0, deep(2)), (1, deep(2))]); mid = int(np.argmax(np.convolve(np.abs(x), np.ones(4000), "same"))); n = int(.34 * SR); ho = x[max(0, mid - n // 2):][:n]; y = np.zeros(int(2.6 * SR))
    for k in range(4):
        h = tape(ho, [(0, 1.15 - .05 * k), (1, .8 - .05 * k)]); h = h * np.hanning(len(h)) ** .6 * (1 - .08 * k); a = int(k * .5 * SR); y[a:a + len(h)] += h[:len(y) - a]
    save("bosslaugh", 1, room(y, 2, .4), .85)


def boss_music():
    """The same carol an octave down and faster, with the Dies Irae tolling over it"""
    m = Score(80, 156)
    boom, tap = drum(1.1, 46), drum(.5, 88, 1.7)
    for bar, c in enumerate(CHORDS):
        r, th, f = TRIAD[c]
        for k in range(8): m.add(bar * 4 + k / 2, strings(hz((r if k % 4 < 3 else f) + "1"), .32, 1100), .55 if k % 2 == 0 else .4)
        for n in (r + "2", th + "3", f + "3"): m.add(bar * 4, choir(hz(n), 4.4 * m.beat), .2)
        for b, l in ((0, 1), (.5, .5), (1.5, .8), (2, .9), (3, .6), (3.5, .7)): m.add(bar * 4 + b, boom, .7 * l)
        for b in (1, 3): m.add(bar * 4 + b, tap, .38)
        m.add(bar * 4, bell(hz(("F", "E", "F", "D")[bar % 4] + "3"), 4, .8), .2)
    for at, n, length in tune(): m.add(at, horn(hz(n) / 4, length * m.beat * .96), .6)
    return room(m.x, 1.7, .3, 3200, loop=True)


def combo_sounds():
    """The two-turn spin, and blood landing on snow"""
    u = rng.uniform
    for i in range(1, 3):
        a, b = swish(.95, .2, 200, u(1300, 1600), .08), swish(.95, .46, 200, u(1500, 1900), .1); save("spin", i, a + 1.15 * b, .85)
    for i in range(1, 5):
        t = T(.4); y = np.zeros(len(t))
        for _ in range(int(u(14, 24))):  # a slap, then drops pattering down
            at = .01 + rng.exponential(.07); f = u(260, 900); s = np.maximum(t - at, 0); y += (t > at) * u(.2, .7) * np.sin(2 * np.pi * f * s * (1 + 1.4 * np.exp(-s / .006))) * np.exp(-s / u(.006, .018))
        wet = shape(noise(.4) * np.exp(-t / .045), lambda a, f: bell_shape(np.log2(np.maximum(f, 20)), np.log2(750), .9)); save("splat", i, wet / np.abs(wet).max() + .45 * y, .7)


def make(which):
    u = rng.uniform
    if which == "combos": combo_sounds()
    if which == "boss": boss_sounds()
    if which == "bossmusic": save("musicboss", 1, boss_music(), .78, loop=True)
    if which == "body":
        for i in range(1, 7): save("step", i, crunch(.34, u(.9, 1.15), u(.85, 1.15)))
        for i in range(1, 5): save("elfstep", i, crunch(.26, u(.6, .75), u(1.35, 1.7)), .6)
        for i in range(1, 5): save("swing", i, swish(.5, u(.07, .1), u(260, 340), u(1500, 2100), .07))
        for i in range(1, 3): save("heavy", i, swish(.85, u(.13, .17), 160, u(1000, 1300), .1) + .4 * swish(.85, .24, 200, 700, 0))
        for i in range(1, 6): save("slice", i, cut())
        for i in range(1, 3):
            t = T(.42); straw = (rng.random(len(t)) < .03 * bell_shape(t, .12, .07)) * rng.normal(0, 1, len(t))
            save("dodge", i, 1.0 * swish(.42, .1, 300, 900, 0) + shape(straw, lambda a, f: bell_shape(np.log2(np.maximum(f, 20)), 11.6, .8)) * 2.5, .7)
        t = T(.12); save("select", 1, np.sin(2 * np.pi * 900 * t) * np.exp(-t / .012) + .7 * np.sin(2 * np.pi * 410 * t) * np.exp(-t / .03), .5)
    if which == "voices": real_voices()
    if which == "madeupvoices":  # the first version, all code: kept in case the recordings are ever missing
        for i in range(1, 6):
            p = u(210, 290)
            save("elfattack", i, voice(.42, [(0, p), (.1, p * 1.45), (.4, p * .85)], [(0, "i"), (.09, "a"), (.4, "A")], [(0, 0), (.05, .7), (.12, 1), (.3, .6), (.41, 0)], .8, .5, .15, [(0, .5), (.06, .1), (.4, 0)]), .6)
        for i in range(1, 6):
            p = u(290, 400); v = rng.permutation(["a", "A", "o", "e"])
            save("elfhurt", i, voice(.36, [(0, p), (.06, p * 1.2), (.34, p * .55)], [(0, v[0]), (.3, v[1])], [(0, 0), (.015, 1), (.16, .75), (.34, 0)], .8, .6, .2, [(0, .3), (.05, 0), (.34, .15)]), .5)
        for i in range(1, 6):
            p = u(330, 440); s = u(.9, 1.3)
            save("elfdie", i, voice(s, [(0, p), (.1, p * 1.25), (s * .5, p * .8), (s, p * .33)], [(0, "a"), (s * .5, "A"), (s, "u")], [(0, 0), (.02, 1), (s * .45, .8), (s * .8, .3), (s, 0)], .8, .75, .25, [(0, .2), (s * .6, .1), (s * .85, .35), (s, 0)]), .6)
        for i in range(1, 5):
            p, n = u(240, 310), int(rng.integers(3, 6)); L, A, W = [(0, 0)], [], [(0, 0)]
            for k in range(n):
                a = .03 + k * .15; L += [(a, 0), (a + .035, 1 - .12 * k), (a + .085, .2), (a + .11, 0)]; W += [(a - .02, .5), (a + .03, .1), (a + .12, .25)]
            s = .15 * n + .12
            save("elfgiggle", i, voice(s, [(0, p * 1.25), (s, p * .8)], [(0, "e"), (s, "A" if i % 2 else "i")], L, .8, .45, .1, W), .7)
        for i in range(1, 4):
            p = u(78, 98); t = T(.6); x = voice(.6, [(0, p * 1.3), (.12, p), (.55, p * .7)], [(0, "o"), (.5, "u")], [(0, 0), (.03, 1), (.3, .6), (.58, 0)], 1.15, .9, .3)
            save("herohurt", i, x + .5 * crunch(.6, 1, .6))
        x = voice(2.2, [(0, 120), (.4, 92), (2.2, 42)], [(0, "a"), (1, "o"), (2.2, "u")], [(0, 0), (.06, 1), (1.2, .7), (2.15, 0)], 1.2, 1.0, .35)
        save("herodie", 1, room(x, 1.8, .5))
    if which == "events":
        x = np.zeros(int(6.5 * SR)); b = bell(98, 6, 1.1)
        x[:len(b)] += b; q = int(1.15 * SR); x[q:q + len(b)] += .8 * b[:len(x) - q]
        save("wave", 1, room(x, 2.5, .4))
        x = np.zeros(int(4 * SR))
        for k, n in enumerate(("E5", "B4", "G4", "E4")): b = musicbox(hz(n), 2.6); a = int(k * .16 * SR); x[a:a + len(b)] += b
        b = bell(hz("E3"), 3.4, .7); a = int(.5 * SR); x[a:a + len(b)] += .6 * b[:len(x) - a]
        save("clear", 1, room(x, 2, .5), .7)
        x = np.zeros(int(9 * SR))
        for k, (n, l) in enumerate((("F", 1), ("E", 1), ("F", 1), ("D", 3.2))):
            a = int(k * .85 * SR)
            for o, g in (("2", .8), ("3", 1), ("4", .5)):
                y = choir(hz(n + o), l * 1.05) * 1.2 + horn(hz(n + o), l * 1.05); x[a:a + len(y)] += g * y
            b = bell(hz(n + "3"), 5, .8); x[a:a + len(b)] += .5 * b[:len(x) - a]; d = drum(1.2, 50); x[a:a + len(d)] += 1.6 * d
        save("win", 1, room(x, 3, .5))
        x = np.zeros(int(7 * SR)); at = 0
        for n, l in (("C6", 1), ("B5", .75), ("A5", .25), ("G5", 1.5), ("F5", .5), ("E5", 1), ("D5", 1), ("C5", 2)):
            b = musicbox(hz(n), 2.6) + .3 * musicbox(hz(n) / 2, 2.6); a = int(at * .42 * SR); x[a:a + len(b)] += b[:len(x) - a]; at += l
        save("lose", 1, room(x, 2.6, .55), .7)
        save("wind", 1, wind(), .6, loop=True)
    if which == "title": save("musictitle", 1, title_music(), .7, loop=True)
    if which == "fight": save("musicfight", 1, fight_music(), .75, loop=True)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for w in sys.argv[1:] or ("body", "voices", "events", "title", "fight", "boss", "bossmusic", "combos"): make(w)
