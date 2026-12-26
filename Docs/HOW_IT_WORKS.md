# How the game works, and how to change it

`Source/HalloweenRevolt/Revolt` is this game's code. The other source folders are Epic's template, copied in by `Setup/setup.py`.
`Content/Revolt` holds the hero, elf, rules, materials and the level `Lvl_Village`.

## The fight

**Combinations.** Slash twice, and the third slash becomes a finishing move. The arrow you hold picks which one. Tapping Space and holding it both work.

| Third slash with | Move | What it does |
|---|---|---|
| no arrow | Reaper's Wheel | spins twice and cuts everything around you; you can walk while spinning |
| up | Grave Rush | dashes straight through a line of elves |
| down | Skull Splitter | leaps and chops; the heaviest hit |
| left or right | Body Fling | a wide sweep that throws bodies to that side |

Elves can't hurt you during a finishing move, but the boss can. Pressing a new arrow breaks off any move except the spin, which you can simply walk. A list on screen shows the moves until you have tried each one, and the Esc menu always shows it. The numbers are in `TickCombo` in `RevoltHeroCharacter.cpp`.

**Blood.** `RevoltBlood.cpp` does all of it: drops, mist, stains on the snow (the newest 90 stay), pools under bodies, and spatter on elves, Santa and the scythe.

**Snow.** `RevoltSnow.cpp` runs both kinds. Falling: 14,000 flakes that drift, flutter and blow in gusts, all worked out by `M_Snowflake` on the graphics chip; the final fight turns it into a storm. On the ground: each foot that comes to rest is stamped into one picture of the village (`T_Tracks`), and the ground material `M_SnowTerrain` shows it as a real hollow. The scarecrow, the elves and Santa all leave prints, and the falling snow fills them in over two to three minutes (`FillTime`).

The camera follows by itself: left and right swing it round, and with no arrow held it turns to the closest elf. The mouse does not turn it. The speeds are `SteerSpeed` and `FindElfSpeed` in `RevoltHeroCharacter.h`.

After the third wave comes the final boss, Santa. Red on the snow shows where each attack will land: walk out of it, then slash. At half health he speeds up and calls three elves, and each of those gives back a little health. If you lose to him, Space brings you straight back to him; "Start over" in the menu goes back to the first wave.

Santa is `RevoltBoss.h`: health, damage, warning times and sizes are all listed there and in the first function of `RevoltBoss.cpp`. His body is `SK_Santa`, made from the two pictures in `Art/Generated/santa_front.jpg` and `santa_back.jpg` (prompts in `Docs/IMAGE_PROMPTS.md`).

The big tree is solid as far out as its branches. It hides, but keeps its shadow, while it stands between the camera and the fight (`ClearView` in `RevoltGameMode.cpp`). `BackLight` on the hero lights only the hero, so the dark coat stays visible against Santa.

Extras you don't need: Shift dodges, WASD also moves, left click also slashes, holding right click does a heavy slash, R also restarts after an ending.

## The tools

Scripts "sent with `Tools/mcp.py py`" run inside the open editor. `Tools/film_open.sh` opens the project with that connection on port 8011.

- `Tools/make_terrain.py`, then `import_terrain.py` and `look.py` (both sent with `Tools/mcp.py py`): the snow terrain, night sky, fog, lamps and grading.
- `Tools/make_houses.py`, then `import_houses.py` and `village.py` (the last two sent with `Tools/mcp.py py`): splits the Fab houses, builds the lantern posts, and lays out the village. Run `village.py` again after `look.py`, because it moves the lights onto the lanterns.
- `Tools/bot_test.sh 3 50`: three self-playing test runs without graphics.
- `Tools/boss_test.sh 80`: three self-playing boss fights without graphics; two walk out of the red marks, one never does.
- `Tools/long_test.sh`: four copies play whole games back to back for a minute, to see how often each style of play wins.
- `Tools/make_blood.py`, then `Tools/import_blood.py`: draw the blood shapes, then make the blood and scythe trail materials.
- `Tools/make_warning.py`: makes the red mark.

- `Tools/rig_hero.py`, then `Tools/import_hero.py`: fit the generated scarecrow to Unreal's skeleton and import it.
- The scythe and how it is held: `Tools/make_grip.py` closes both hands around the handle, `Tools/make_scythe.py` and `Tools/make_scythe_skin.py` make the scythe, and `Tools/import_scythe.py` (sent with `Tools/mcp.py py`) brings them in. Every stance and swing is a line in `Tools/grip_moves.py`: try one with `Tools/pose_preview.py OUT.png split`, then run `Tools/export_grip.py` and `Tools/compile.sh`. The two plain slashes must land .46 s after the key, and the finishing moves when `ARevoltHeroCharacter::TickCombo` cuts.
- The trailer: `Tools/film_shots.py` is the list of story shots. `Tools/film_look.sh SHOT` rebuilds one and films rough pictures, `Tools/film_render.sh film` films the finished ones that are missing, and `Tools/film_plays.sh` films the gameplay. `Tools/trailer_picks.py` says which seconds of play are used, `Tools/trailer_cut.py` is the edit. Then run `trailer_pick.py`, `trailer_sound.py` and `trailer_make.py`. The title at the end is one still picture of snow, taken from the shot `S17_snow`.
- `Tools/make_snow.py`, then `Tools/import_snow.py`, then `Tools/import_terrain.py` with `REVOLT_ONLY=material`: the boot stamp, the flakes, and the ground that shows the prints.
- `Tools/make_model.sh`: turns a front and a back picture into a 3D model on kie.ai. This costs money each time, about $0.63, and needs your own key in `KIE_API_KEY`.
- `Tools/rig_elves.py`, then `Tools/import_elves.py`: the same for the two elves and Santa. The first lines of each file show how to do Santa alone. `mannequin_bones.json` holds the skeleton they are fitted to.
- `Tools/make_sounds.py`, then `Tools/import_sounds.py` (sent with `Tools/mcp.py py`): make every sound and tune, and import them. To use a real recording, save it over the `.wav` of the same name in `Art/Sound` and import again.
- `Tools/menu_test.sh 1` (or 2, 3): quits the real game by mouse, arrow keys or Cmd+Q and checks that it closes.
- `Tools/keys_test.sh`: presses real keys in a real window (start, steer, slash, dodge) and reports speed and memory. This and `photo_test.sh` test the app; set `EDITOR_RUN=1` to test the editor version.
- `Tools/photo_test.sh 30`: self-playing fight in a real window, with photos in `~/Library/Application Support/Epic/HalloweenRevolt/Saved/Screenshots/Mac`.
- `Tools/mcp.py`: sends scripts to the open editor and takes screenshots.

Picture: the game draws at the screen's full 3024 dots for text and menus. The 3D picture is finished at 67% of that and `ARevoltGameMode::TunePicture` trades fresh detail (52 to 75%) for a steady 60 frames a second.
