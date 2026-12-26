"""Lays the rough frames of each shot side by side. film_sheet.py OUT.jpg [shot ...]"""
import glob, os, sys
from PIL import Image, ImageDraw
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../Saved/Trailer/look/")
names = sys.argv[2:] or sorted(os.listdir(D)); W, H, N = 480, 270, 4
s = Image.new("RGB", (W * N, H * len(names)))
for r, n in enumerate(names):
    f = sorted(glob.glob(D + n + "/*.jp*g") + glob.glob(D + n + "/*.png"))
    for c, p in enumerate(f[:N]): s.paste(Image.open(p).convert("RGB").resize((W, H), Image.LANCZOS), (c * W, r * H))
    ImageDraw.Draw(s).text((6, r * H + 4), n, fill="white")
s.save(sys.argv[1], quality=90)
