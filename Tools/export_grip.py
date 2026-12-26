"""Writes the grips and swings of grip_moves.py and hero_grip.json into Source/HalloweenRevolt/Revolt/RevoltGripMoves.inl"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from grip_moves import MOVES, CARRY, HELD
v = lambda p: "FVector(%s)" % ", ".join("%.4g" % x for x in p)
def pose(p): return "{ %s, %s, %s, %.3ff, %.3ff, %.3ff, %.3ff, %.3ff, %.3ff }" % (v(p["G"]), v(p["D"]), v(p["B"]), p["yaw"], p["lean"], p["own"], p["zr"], -40 if p["zl"] is None else p["zl"], p["zl"] is not None)
hands = json.load(open(HERE + "/../Art/Generated/hero_grip.json"))["hands"]
out = ["// Written by Tools/export_grip.py. Change Tools/grip_moves.py instead.", "static const FRevoltGrip Carry = %s;" % pose(CARRY), "static const FRevoltGrip Reaper = %s;" % pose(HELD), "struct FMoment { float At; FRevoltGrip Pose; };"]
for n, keys in MOVES.items(): out.append("static const TArray<FMoment> Move_%s = {\n%s };" % (n, ",\n".join("\t{ %.3ff, %s }" % (t, pose(p)) for t, p in keys)))
out.append("/** Where the handle runs through each fist in the rest pose, and which way: right, left */\nstatic const FVector Through[2] = { %s, %s };\nstatic const FVector Along[2] = { %s, %s };" % tuple("FVector(%s)" % ", ".join("%.5f" % x for x in hands[h][k]) for k in ("through", "along") for h in ("hand_r", "hand_l")))
open(HERE + "/../Source/HalloweenRevolt/Revolt/RevoltGripMoves.inl", "w").write("\n".join(out) + "\n")
