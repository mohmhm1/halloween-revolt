#!/usr/bin/env python3
"""Fills in the parts of this project that belong to Epic Games, from your own copy of Unreal Engine 5.9.

  python3 Setup/setup.py            (set UE_ROOT if Unreal is not in /Users/Shared/Epic Games/UE_5.9)

It copies Epic's Third Person template (code, settings, mannequin and animations) into this folder, gives it this
project's name, and makes the three small code changes the game needs. Running it again changes nothing.
If Epic's template is not the one it expects, it stops before writing anything."""
import json
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UE = os.environ.get("UE_ROOT", "/Users/Shared/Epic Games/UE_5.9")
TEMPLATE = os.path.join(UE, "Templates/TP_ThirdPerson")
SHARED = os.path.join(UE, "Templates/TemplateResources/High")
DONE = os.path.join(HERE, "Source/HalloweenRevolt/HalloweenRevolt.Build.cs")

# file: list of (what Epic's template says, what this game needs)
PATCHES = {
    "Source/HalloweenRevolt/HalloweenRevolt.Build.cs": [
        ('"Slate"\n', '"Slate",\n\t\t\t"SlateCore",\n\t\t\t"RHI",\n\t\t\t"AudioMixer",\n\t\t\t"CinematicCamera"\n'),
        ('PublicIncludePaths.AddRange(new string[] {\n', 'PublicIncludePaths.AddRange(new string[] {\n\t\t\t"HalloweenRevolt/Revolt",\n')],
    "Source/HalloweenRevolt/Variant_Combat/CombatCharacter.cpp": [
        ("ACombatCharacter::ACombatCharacter()", "ACombatCharacter::ACombatCharacter(const FObjectInitializer& Init) : Super(Init)")],
    "Source/HalloweenRevolt/Variant_Combat/CombatCharacter.h": [
        ("\tACombatCharacter();", "\tACombatCharacter(const FObjectInitializer& Init = FObjectInitializer::Get());")],
    "Config/DefaultEngine.ini": [
        ("GameDefaultMap=/Game/ThirdPerson/Lvl_ThirdPerson.Lvl_ThirdPerson", "GameDefaultMap=/Game/Revolt/Lvl_Village.Lvl_Village"),
        ("EditorStartupMap=/Game/ThirdPerson/Lvl_ThirdPerson.Lvl_ThirdPerson", "EditorStartupMap=/Game/Revolt/Lvl_Village.Lvl_Village"),
        ("[/Script/Engine.RendererSettings]\n", "[/Script/Engine.RendererSettings]\nr.Nanite.AllowTessellation=1\nr.Nanite.Foliage=1\nr.VirtualTextures=True\n"
                                                "r.Nanite.Tessellation=1\nr.VolumetricFog.TemporalReprojection=1\n")],
    "Config/DefaultGame.ini": [("ProjectName=Third Person Game Template", "ProjectName=Halloween Revolt")],
}
APPEND = {"Config/DefaultEngine.ini": "Setup/engine_additions.ini", "Config/DefaultGame.ini": "Setup/game_additions.ini"}


def named(text):
    return text.replace("TP_THIRDPERSON", "HALLOWEENREVOLT").replace("TP_ThirdPerson", "HalloweenRevolt").replace("tp_thirdperson", "halloweenrevolt")


def files(root):
    for base, _, names in os.walk(root):
        for n in names:
            if n != ".DS_Store":
                yield os.path.relpath(os.path.join(base, n), root)


def main():
    if os.path.exists(DONE):
        print("Already set up. To do it again, delete Source/HalloweenRevolt/HalloweenRevolt.Build.cs first."); return
    try:
        v = json.load(open(os.path.join(UE, "Engine/Build/Build.version")))
    except OSError:
        sys.exit("No Unreal Engine at %s. Install 5.9 with the Epic Games Launcher, or set UE_ROOT." % UE)
    if (v["MajorVersion"], v["MinorVersion"]) != (5, 9):
        sys.exit("This needs Unreal Engine 5.9; %s is %d.%d." % (UE, v["MajorVersion"], v["MinorVersion"]))

    text, binary = {}, []
    for folder in ("Source", "Config"):
        for rel in files(os.path.join(TEMPLATE, folder)):
            if rel in ("TemplateDefs.ini", "config.ini"):
                continue
            with open(os.path.join(TEMPLATE, folder, rel), encoding="utf-8-sig", newline="") as f:
                text[folder + "/" + named(rel)] = named(f.read()).replace("\r\n", "\n")
    for rel in files(os.path.join(TEMPLATE, "Content")):
        binary.append((os.path.join(TEMPLATE, "Content", rel), "Content/" + rel))
    for pack in ("Characters", "Input", "LevelPrototyping"):
        root = os.path.join(SHARED, pack, "Content")
        for rel in files(root):
            binary.append((os.path.join(root, rel), "Content/%s/%s" % (pack, rel)))

    problems = []
    for path, changes in PATCHES.items():
        for old, new in changes:
            if text.get(path, "").count(old) != 1:
                problems.append("%s: expected exactly one %r" % (path, old.strip()))
            else:
                text[path] = text[path].replace(old, new)
    for path, extra in APPEND.items():
        if path in text:
            text[path] = text[path].rstrip("\n") + "\n\n" + open(os.path.join(HERE, extra)).read()
    if problems:
        sys.exit("Epic's template has changed, so nothing was written:\n  " + "\n  ".join(problems))

    for src, rel in binary:
        to = os.path.join(HERE, rel)
        if not os.path.exists(to):
            os.makedirs(os.path.dirname(to), exist_ok=True); shutil.copy(src, to)
    late = "Source/HalloweenRevolt/HalloweenRevolt.Build.cs"   # written last: it marks the setup as finished
    for rel in sorted(text, key=lambda r: r == late):
        to = os.path.join(HERE, rel); os.makedirs(os.path.dirname(to), exist_ok=True)
        with open(to, "w", encoding="utf-8") as f:
            f.write(text[rel])
    print("Copied %d content files and %d code and settings files from Unreal Engine %d.%d.%d." % (len(binary), len(text), v["MajorVersion"], v["MinorVersion"], v["PatchVersion"]))


if __name__ == "__main__":
    main()
