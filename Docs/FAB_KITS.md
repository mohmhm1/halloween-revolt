# The Fab kits, and exactly how to add them

All of these were free on 24 December 2026, and each page said "Allows usage with AI: Yes". Check both again before you add them: sellers can change them.

You need a free Epic Games account. The first time, Fab asks you to accept its licence. Only you can do that, not an AI.

**In Unreal:** open the project, then Window > Fab, sign in, and search for each kit. Choose the quality in the table, because the village looks for that version by name.
An AI agent connected to Unreal can do it too, with `FabToolset.InstallFabListing` and the listing id, once you have accepted the licence.

| Kit | Listing | Format and quality | Where it lands in `Content` |
| --- | --- | --- | --- |
| Fantasy Medieval Village Houses (karaman) | [be95d930-b38b-46b9-ac9e-66ee82b72214](https://www.fab.com/listings/be95d930-b38b-46b9-ac9e-66ee82b72214) | glb | `Fab/Fantasy_Medieval_Village_Houses` |
| Snow Pile A | [8e55612b-1f02-4262-aad4-f1a00dfa7c62](https://www.fab.com/listings/8e55612b-1f02-4262-aad4-f1a00dfa7c62) | gltf, High (tier 1) | `Fab/Megascans/3D/Snow_Pile_A_xgxhcjxqx/High` |
| Snow Pile B | [1f1f8a8f-2b0b-4ddf-aa80-5c0578e3b46c](https://www.fab.com/listings/1f1f8a8f-2b0b-4ddf-aa80-5c0578e3b46c) | gltf, High (tier 1) | `Fab/Megascans/3D/Snow_Pile_B_xeslbfbqx/High` |
| Snow Embankment | [3d107ff1-74c8-47ae-82b5-c5e9e2146beb](https://www.fab.com/listings/3d107ff1-74c8-47ae-82b5-c5e9e2146beb) | gltf, High (tier 1) | `Fab/Megascans/3D/Snow_Embankment_uhqffeyfa/High` |
| Street Cobblestone | [cc11217a-8a34-4704-988e-e8c6fa61d301](https://www.fab.com/listings/cc11217a-8a34-4704-988e-e8c6fa61d301) | gltf, Medium (tier 2) | `Fab/Megascans/3D/Street_Cobblestone_sbeuj/Medium` |
| Modular Wooden Fence | [117eb23f-f678-4419-8752-7bc15ebe9620](https://www.fab.com/listings/117eb23f-f678-4419-8752-7bc15ebe9620) | gltf, Medium (tier 2) | `Fab/Megascans/3D/Modular_Wooden_Fence_xfrobaziy/Medium` |
| Norway Spruce | [f87364c9-10a2-4834-8566-a0291c717758](https://www.fab.com/listings/f87364c9-10a2-4834-8566-a0291c717758) | unreal-engine, asset pack for 5.8 | `Megaplant_Library/Tree_Norway_Spruce` |
| Nordmann Fir (Holiday Edition) | [6fa638b3-ebe7-4ebb-b560-07c6d73138c7](https://www.fab.com/listings/6fa638b3-ebe7-4ebb-b560-07c6d73138c7) | unreal-engine, asset pack for 5.8 | `Megaplant_Library/Tree_Nordmann_Fir` |

**In a web browser**, download two sets of files into this folder. The setup reads them straight from disk:

1. The houses again, as `glb`. Unzip and save the model as `Art/Fab/houses/village_houses.glb` (about 74 MB).
2. [Fresh Snow](https://www.fab.com/listings/6b239c80-a0e3-48a4-a9bd-fdbb47ad539e), JPG. 2K is enough. Put these four in `Art/Fab/snow`:
   `Fresh_Snow_ugkieimdy_2K_BaseColor.jpg`, `..._Normal.jpg`, `..._Roughness.jpg`, `..._Displacement.jpg`.

Then run `Setup/finish.sh`. It names anything that is still missing.

The two trees are listed "for 5.8". They work in 5.9: choose the newest version offered.

When you are done, save only the new kit files (File > Save All asks about each one). Do **not** save `Lvl_Village` before the setup has finished: the houses it needs are not there yet. If it was saved by accident, bring it back with `git checkout -- Content/Revolt/Lvl_Village.umap`.

If a kit has a different version when you add it, its folder can get another name. Then rename or move that folder in Unreal's Content Browser to the name in the table: the level and `Setup/finish.sh` both look for these names.
