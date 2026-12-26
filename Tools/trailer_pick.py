"""Cuts the chosen moments out of the filmed play into Saved/Trailer/plays/<name>.mkv (60 pictures a second) with the sounds of those moments beside them.
PICKS: name -> pieces of (raw film, from second, to second, speed). Speed .5 is smooth slow motion, as the raw film has 120 pictures a second."""
import os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); P = HERE + "/../Saved/Trailer/"; os.makedirs(P + "plays", exist_ok=True)
from trailer_picks import PICKS
for name in sys.argv[1:] or PICKS:
    parts, heard, at = [], [], 0.0
    for k, (raw, a, b, speed) in enumerate(PICKS[name]):
        parts.append((P + f"raw/{raw}.mkv", a, b, speed))
        for line in open(P + f"raw/{raw}.txt"):
            w = line.split()
            if w[1] != "COMBO" and a - .25 <= float(w[0]) < b: heard.append((at + (float(w[0]) - a) / speed, w[1], float(w[2]) * max(.25, 1 - float(w[4]) / 2600), float(w[3]) * (1 if speed == 1 else .5 + .5 * speed)))
        at += (b - a) / speed
    cmd = ["ffmpeg", "-v", "error", "-y"]
    for f, a, b, _ in parts: cmd += ["-ss", f"{a:.4f}", "-t", f"{b - a:.4f}", "-i", f]
    chain = "".join(f"[{i}]setpts=(PTS-STARTPTS)/{s},fps=60[p{i}];" for i, (_, _, _, s) in enumerate(parts)) + "".join(f"[p{i}]" for i in range(len(parts))) + f"concat=n={len(parts)}"
    subprocess.check_call(cmd + ["-filter_complex", chain, "-c:v", "libx264", "-preset", "fast", "-crf", "10", P + f"plays/{name}.mkv"])
    open(P + f"plays/{name}.txt", "w").write("".join("%.3f %s %.3f %.3f\n" % h for h in sorted(heard))); print(name, "%.2f s, %d sounds" % (at, len(heard)))
