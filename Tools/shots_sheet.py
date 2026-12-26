"""Contact sheet of finished shots: shots_sheet.py OUT.jpg COLUMNS file.mkv..."""
import subprocess, sys, json
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw
out, cols, files = sys.argv[1], int(sys.argv[2]), sys.argv[3:]; w, h = 1920 // cols, 1080 // cols
def grab(a):
    f, k = a; d = float(json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", f]))["format"]["duration"])
    raw = subprocess.check_output(["ffmpeg", "-v", "error", "-ss", "%.3f" % (d * (k + .5) / cols), "-i", f, "-frames:v", "1", "-vf", f"scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]); return Image.frombytes("RGB", (w, h), raw)
jobs = [(f, k) for f in files for k in range(cols)]; s = Image.new("RGB", (w * cols, h * len(files)))
with ThreadPoolExecutor(4) as p:
    for i, im in enumerate(p.map(grab, jobs)): s.paste(im, (i % cols * w, i // cols * h))
d = ImageDraw.Draw(s)
for i, f in enumerate(files): d.text((6, i * h + 4), f.split("/")[-1], fill="yellow")
s.save(out, quality=90)
