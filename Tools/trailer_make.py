"""Cuts the trailer from trailer_cut.py: story shots, plays, cards and the title, then lays Saved/Trailer/sound.wav under it.
Usage: trailer_make.py [out.mp4] [--quick]   quick: small and fast, for looking at the edit. Missing shots show as named grey cards."""
import os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); P = os.path.normpath(HERE + "/..") + "/"
from trailer_cut import CUT, LENGTH
QUICK = "--quick" in sys.argv; OUT = ([a for a in sys.argv[1:] if not a.startswith("-")] or [P + "Trailer/HalloweenRevolt_trailer.mp4"])[0]
W, H = (960, 540) if QUICK else (2560, 1440); FPS = 30 if QUICK else 60; TMP = P + "Saved/Trailer/parts/"; os.makedirs(TMP, exist_ok=True); os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
BAR = round(H * (1 - 16 / 9 / 2.39) / 2)  # the story is wide-screen; the plays open up to the full picture
FONT = "/System/Library/Fonts/Supplemental/"; CREAM, FIRE = (238, 226, 206), (255, 122, 24)


def words(text, size, colour, track=.16, font="Trattatello.ttf"):
    """Spaced-out letters with a soft glow, on nothing"""
    f = ImageFont.truetype(FONT + font, size); wide = int(sum(f.getlength(c) + size * track for c in text)); im = Image.new("RGBA", (wide + size * 2, size * 3)); d = ImageDraw.Draw(im); x = size
    for c in text: d.text((x, size * .8), c, font=f, fill=colour + (255,)); x += f.getlength(c) + size * track
    glow = Image.new("RGBA", im.size, colour + (0,)); glow.putalpha(im.getchannel("A").filter(ImageFilter.GaussianBlur(size * .28)).point(lambda a: int(a * .55))); return Image.alpha_composite(glow, im)


def ember(im):
    """Letters lit from below: pale at the foot, deep red at the top, over a dark edge"""
    h = im.height; k = np.clip((np.arange(h) / h - .27) / .33, 0, 1)[:, None, None]; hot = np.array([196, 40, 8]) * (1 - k) + np.array([255, 178, 70]) * k; a = np.asarray(im).copy(); a[..., :3] = np.broadcast_to(hot, a[..., :3].shape)
    dark = Image.new("RGBA", im.size, (6, 4, 10, 0)); dark.putalpha(im.getchannel("A").filter(ImageFilter.GaussianBlur(h * .012)).point(lambda v: min(255, int(v * 1.3)))); return Image.alpha_composite(dark, Image.fromarray(a))


def pipe(path, extra=()):
    return subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", *CODE, path], stdin=subprocess.PIPE)


CODE = ["-c:v", "libx264", "-preset", "veryfast" if QUICK else "medium", "-crf", "24" if QUICK else "20", "-pix_fmt", "yuv420p", "-r", str(FPS), "-g", str(FPS), "-video_track_timescale", "15360", "-an"]
FINISH = "vignette=angle=0.42," + ("" if QUICK else "noise=alls=2:allf=t,") + "format=yuv420p"


def card(path, text, frames):
    im = words(text, H // 13, CREAM); im = im.resize((int(im.width * min(1, W * .86 / im.width)), int(im.height * min(1, W * .86 / im.width))), Image.LANCZOS); p = pipe(path)
    for i in range(frames):
        t = i / FPS; k = min(1, t / .35, (frames / FPS - t) / .3); z = 1 + .03 * t; big = im.resize((int(im.width * z), int(im.height * z)), Image.BICUBIC)
        big.putalpha(big.getchannel("A").point(lambda a: int(a * max(k, 0)))); f = Image.new("RGB", (W, H)); f.paste(big, ((W - big.width) // 2, (H - big.height) // 2), big); p.stdin.write(f.tobytes())
    p.stdin.close(); return p.wait()


def smooth(h, w, cell, seed):
    """Soft noise from 0 to 1"""
    k = np.random.default_rng(seed).random((max(2, h // cell), max(2, w // cell))); im = np.asarray(Image.fromarray((k * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), np.float32) / 255; return im


def title(path, frames):
    """The name in burning letters over one still picture of falling snow, and what it is built on"""
    raw = subprocess.check_output(["ffmpeg", "-v", "error", "-ss", "0.2", "-i", P + "Saved/Trailer/shots/S17_snow.mkv", "-vf", f"scale={W}:{H}:flags=lanczos,eq=contrast=1.05,vignette=angle=0.6", "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"])
    still = Image.frombytes("RGB", (W, H), raw); p = pipe(path); long = frames / FPS; lines = []
    for text, size, track, y, start in (("HALLOWEEN", round(H * .15), .12, .27, .05), ("REVOLT", round(H * .24), .1, .46, .67)):
        im = ember(words(text, size, FIRE, track)); lines.append((im, smooth(im.height, im.width, max(4, size // 5), size), y, start))
    small = words("Built on Unreal Engine 5", round(H * .044), CREAM, .14)
    for i in range(frames):
        t = i / FPS; sky = still.copy()
        for im, heat, y, start in lines:
            a = t - start
            if a < 0: continue
            k = min(1, a / .16); z = 1 + .5 * (1 - min(1, a / .22)) ** 2  # lands hard, then holds still
            # uneven fire in the letters, white-hot as they land
            glow = .70 + .50 * heat; hot = .75 * max(0, 1 - a / .45) ** 1.5; q = np.asarray(im).astype(np.float32)
            q[..., :3] *= glow[..., None] * np.array([1.12, .92, .85], np.float32); q[..., :3] += (np.array([255, 236, 205], np.float32) - q[..., :3]) * hot * (q[..., :1] > 60)
            q[..., 3] *= k; q = Image.fromarray(np.clip(q, 0, 255).astype(np.uint8)); q = q.resize((int(im.width * z), int(im.height * z)), Image.BILINEAR)
            sky.paste(q, (int(W / 2 - q.width / 2), int(H * y - q.height * .46)), q)
        if t > 1.6: q = small.copy(); q.putalpha(small.getchannel("A").point(lambda v: int(v * min(1, (t - 1.6) / .5)))); sky.paste(q, (int(W / 2 - q.width / 2), int(H * .66 - q.height * .46)), q)
        f = np.asarray(sky); e = min(1, max(0, (long - t) / 1.1)); g = max(0, 1 - t / .16) * .5
        if e < 1 or g > 0: f = np.clip(f.astype(np.float32) * e + 255 * g, 0, 255).astype(np.uint8)
        p.stdin.write(f.tobytes())
    p.stdin.close(); return p.wait()


LIFT = {"S12_last": 1.35}  # shots too dark to read on a phone


def film(path, src, start, long, frames, wide):
    look = f"eq=contrast=1.05:saturation=1.07:gamma={LIFT.get(os.path.basename(src)[:-4], 1.0)}," + (f"drawbox=0:0:iw:{BAR}:black:fill,drawbox=0:ih-{BAR}:iw:{BAR}:black:fill," if wide else "")
    return subprocess.call(["ffmpeg", "-v", "error", "-y", "-ss", f"{start:.4f}", "-i", src, "-vf", f"scale={W}:{H}:flags=lanczos:in_range=auto:out_range=tv:out_color_matrix=bt709,fps={FPS},tpad=stop_mode=clone:stop_duration=1,{FINISH.replace('format', look + 'format')}", "-frames:v", str(frames), *CODE, path])


def part(job):
    i, (what, start, long), frames = job; path = TMP + "%02d.mp4" % i
    if what == "black": p = pipe(path); p.stdin.write(bytes(W * H * 3) * frames); p.stdin.close(); r = p.wait()
    elif what == "title": r = title(path, frames)
    elif what.startswith("card:"): r = card(path, what[5:], frames)
    else:
        name = what.split(":")[-1]; src = P + (f"Saved/Trailer/plays/{name}.mkv" if ":" in what else f"Saved/Trailer/shots/{name}.mkv")
        if not os.path.exists(src): print("missing", what); r = card(path, "MISSING " + name.upper(), frames)
        else: r = film(path, src, start, long, frames, ":" not in what)
    assert r == 0, what; return path


jobs, at, done = [], 0.0, 0
for i, line in enumerate(CUT): at += line[2]; upto = round(at * FPS); jobs.append((i, line, upto - done)); done = upto
if __name__ == "__main__":
    with ThreadPoolExecutor(4 if QUICK else 2) as pool: paths = list(pool.map(part, jobs))
    open(TMP + "list.txt", "w").write("".join(f"file '{p}'\n" for p in paths))
    subprocess.check_call(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", TMP + "list.txt", "-i", P + "Saved/Trailer/sound.wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-af", "loudnorm=I=-14:TP=-1.2:LRA=11,volume=-1.6dB", "-ar", "48000", "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", OUT])
    print(OUT, "%.1f s, %.0f MB" % (done / FPS, os.path.getsize(OUT) / 1e6))
