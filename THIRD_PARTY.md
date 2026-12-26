# Third-party work

The code in `Source/HalloweenRevolt/Revolt`, `Setup` and `Tools`, and the art the author made, are under the [MIT licence](LICENSE).
MIT does not cover anything in the tables below. None of this is legal advice.

## Epic Games

| What | Where | Terms |
| --- | --- | --- |
| Unreal Engine 5.9 | Not in this repo. You install it with the Epic Games Launcher. | [Unreal Engine EULA](https://www.unrealengine.com/eula/unrealengine) |
| Third Person template: code, settings, mannequin, animations, input | Not in this repo. `Setup/setup.py` copies it from your own Unreal install and makes the listed changes. | Same EULA |
| Three voice recordings (`HoffmanEfforts_PainMedium_01` to `03`) | Not in this repo. `Setup/finish.sh` copies them out of your own Unreal install; the elf, scarecrow and Santa voices are made from them. | Same EULA. Don't publish the recordings or the voices as sound files. |

Files saved by the Unreal editor (`.uasset`, `.umap`) in `Content/Revolt` and `Content/Art` hold the author's work and refer to Epic's template by name.
The character files use the names and layout of the bones in Epic's mannequin, and so does `Tools/mannequin_bones.json`. Use them with Unreal Engine only.

Halloween Revolt uses Unreal® Engine. Unreal® is a trademark or registered trademark of Epic Games, Inc. in the United States of America and elsewhere.
Unreal® Engine, Copyright 1998 – 2026, Epic Games, Inc. All rights reserved. Epic Games did not make, sponsor or endorse this project.

## Fab kits

None of these are in this repo, because Fab's licence does not allow passing the files on. You add them from your own Fab account: see [Docs/FAB_KITS.md](Docs/FAB_KITS.md).
Terms: [Fab Standard License](https://www.fab.com/eula). The Personal tier is for people and companies that earned less than 100,000 US dollars in the last twelve months.

| Kit | Maker |
| --- | --- |
| [Fantasy Medieval Village Houses](https://www.fab.com/listings/be95d930-b38b-46b9-ac9e-66ee82b72214) | karaman |
| Snow Pile A, Snow Pile B, Snow Embankment, Street Cobblestone, Modular Wooden Fence, Fresh Snow | Quixel Megascans |
| Norway Spruce, Nordmann Fir (Holiday Edition) | Megaplants |

## Made with AI services

| What | Made with |
| --- | --- |
| Pictures of the scarecrow, two elves, Santa and the title art, in `Art/Generated` | Google's Nano Banana 3, from the prompts in `Docs/IMAGE_PROMPTS.md` |
| The four 3D characters (`.glb` in `Art/Generated`) | ByteDance's Seed3D 3.0, through [kie.ai](https://kie.ai), from those pictures |

Whether AI-made pictures and models can be owned varies by country.

## Music

The tunes are in the public domain ("God Rest Ye Merry, Gentlemen", "Dies Irae", "Joy to the World"). `Tools/make_sounds.py` plays them; no recording is used.

## Tools

| What | Used for | Licence |
| --- | --- | --- |
| [NumPy](https://numpy.org) | Shapes, sounds and fitting the characters | BSD-3-Clause |
| [Pillow](https://python-pillow.github.io) | Pictures | MIT-CMU |
