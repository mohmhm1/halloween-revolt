# Halloween Revolt

A short third-person action game for the Mac, made with Unreal Engine 5.9 and Claude Code. You are a pumpkin-headed scarecrow with a scythe. The Christmas elves have had their month. You take the village back, wave by wave, until Santa himself comes out. It is bloody, and not for small children.

![The scarecrow in the snowy village](Docs/images/village.jpg)

**Just want to play?** Download the Mac app from [Releases](../../releases). It is free. You need an Apple chip (M1 or later) and macOS 14 or later; 16 GB of memory is advised. The trailer is there too.

**Your Mac will block it the first time**, because the app isn't registered with Apple. To play it:

1. Open the app once. macOS says it can't check it. Click **Done**, not Move to Trash.
2. Open **System Settings > Privacy & Security** and scroll down to the line about Halloween Revolt.
3. Click **Open Anyway** and confirm. After that it opens normally.

Arrow keys walk, Space slashes, Esc pauses and quits. Slash twice, then slash with an arrow held for one of four finishing moves. When the snow turns red, step out of it.

| | |
| --- | --- |
| ![Pictures, 3D model and game for the scarecrow, an elf and Santa](Docs/images/characters.jpg) | ![The scarecrow fighting elves](Docs/images/fight.jpg) |

## Build it yourself

This repo holds the game's own code, characters, level and tools. It does **not** hold Epic's files or the Fab kits, because their licences don't allow it. The setup takes the first from your own Unreal install, and tells you which of the second to add.

You need: a Mac with an Apple chip and about 90 GB free, [Unreal Engine 5.9](https://www.unrealengine.com/download), Xcode with its Metal Toolchain, Python 3.10 or later, and a free Epic Games account for Fab.

```bash
python3 -m venv ~/.halloween-venv && source ~/.halloween-venv/bin/activate   # do the second half again in every new Terminal window
python3 -m pip install -r Setup/requirements.txt
python3 Setup/setup.py      # copies Epic's template from your Unreal and makes three small changes
Setup/finish.sh             # compiles, then lists the Fab kits you still need
```

Add the kits as [Docs/FAB_KITS.md](Docs/FAB_KITS.md) says (all were free), then:

```bash
Setup/finish.sh             # again: brings in the houses, snow and sounds
Tools/build_app.sh          # makes the app
```

Double-click `Play Halloween Revolt.command` to play. Use the app, not the editor's Play button: the editor needs about 18 GB of memory and the app about 6.
If Unreal is not in `/Users/Shared/Epic Games/UE_5.9`, set `UE_ROOT` to its folder first.

## What is where

| Folder | What it holds |
| --- | --- |
| `Source/HalloweenRevolt/Revolt` | The game's code: hero, elves, Santa, blood, snow, menus |
| `Content/Revolt`, `Content/Art` | The level, materials, characters and sounds |
| `Art/Generated` | The character pictures and the 3D models made from them |
| `Setup` | The two setup scripts |
| `Tools` | Scripts that make the art, test the game, film the trailer and package the app |
| `Docs` | [How it works](Docs/HOW_IT_WORKS.md), [picture prompts](Docs/IMAGE_PROMPTS.md), [Fab kits](Docs/FAB_KITS.md) |

`.mcp.json` lets Claude Code talk to the open Unreal editor. It needs the ModelContextProtocol plugin (already on in this project) and its server started: in Unreal, type `ModelContextProtocol.StartServer` in the console.

## Tests

`Tools/bot_test.sh 3 50` plays three games by itself without graphics. `Tools/boss_test.sh 80` plays three boss fights. `Tools/keys_test.sh` presses real keys in the built app.

## Licence

The author's code and art are under the [MIT licence](LICENSE). Epic's engine and template, the Fab kits and the recordings keep their own: see [THIRD_PARTY.md](THIRD_PARTY.md).
The finished app can be shared only as a Shipping build with an end-user licence: `Tools/package_app.sh` makes one, with `Art/App/LICENCE.txt` inside.

Halloween Revolt uses Unreal® Engine. Unreal® is a trademark or registered trademark of Epic Games, Inc. in the United States of America and elsewhere. Unreal® Engine, Copyright 1998 – 2026, Epic Games, Inc. All rights reserved.
