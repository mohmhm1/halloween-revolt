"""Frames of a raw take with their times: raw_sheet.py OUT.jpg NAME FROM UNTIL [COUNT=24]"""
import subprocess, sys, os
from PIL import Image, ImageDraw
out, n, a, b = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4]); c = int((sys.argv + [24])[5]) if len(sys.argv) > 5 else 24
f = os.path.dirname(os.path.abspath(__file__)) + f"/../Saved/Trailer/raw/{n}.mkv"; w, h, cols = 480, 270, 4
raw = subprocess.check_output(["ffmpeg", "-v", "error", "-ss", str(a), "-t", str(b - a), "-i", f, "-vf", f"fps={c / (b - a)},scale={w}:{h}", "-frames:v", str(c), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"])
s = Image.new("RGB", (w * cols, h * -(-c // cols))); d = ImageDraw.Draw(s)
for i in range(len(raw) // (w * h * 3)):
    s.paste(Image.frombytes("RGB", (w, h), raw[i * w * h * 3:(i + 1) * w * h * 3]), (i % cols * w, i // cols * h)); d.text((i % cols * w + 5, i // cols * h + 3), "%.2f" % (a + (i + .5) * (b - a) / c), fill="yellow")
s.save(out, quality=88)
