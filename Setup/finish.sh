#!/bin/zsh
# Second half of the setup, after Setup/setup.py. Compiles the game, prepares the enemies and voices, then brings in the Fab kits.
# It says which Fab kits are still missing. Run it again once they are there. Close the project in Unreal first.
set -e
P="${0:A:h:h}"; cd "$P"; UE="${UE_ROOT:-/Users/Shared/Epic Games/UE_5.9}"; LOG="$P/Saved/Setup"; mkdir -p "$LOG"
unreal() { REVOLT_STEP=$1 "$UE/Engine/Binaries/Mac/UnrealEditor-Cmd" "$P/HalloweenRevolt.uproject" -run=pythonscript -script="$P/Setup/in_unreal.py" \
  -EnablePlugins=NetworkPredictionExtras -AllowCommandletRendering -unattended -nosplash -abslog="$LOG/$1.log" > /dev/null 2>&1 || true
  grep -q "SETUP $1 done" "$LOG/$1.log" || { echo "Unreal could not finish '$1'. See $LOG/$1.log"; grep -E "LogPython: Error" "$LOG/$1.log" | head; exit 1; } }
[[ -f Source/HalloweenRevolt/HalloweenRevolt.Build.cs ]] || { echo "Run python3 Setup/setup.py first."; exit 1; }
python3 -c "import numpy, PIL" 2>/dev/null || { echo "This needs numpy and Pillow: python3 -m pip install -r Setup/requirements.txt"; exit 1; }

echo "1/4 compiling"; Tools/compile.sh | tee "$LOG/compile.txt"; grep -q "Result: Succeeded" "$LOG/compile.txt" || exit 1
if [[ ! -f "$LOG/enemies.done" ]]; then echo "2/4 enemies and voices"; unreal enemies; python3 Tools/make_sounds.py body voices boss > "$LOG/sounds.txt"; touch "$LOG/enemies.done"; fi

echo "3/4 checking the Fab kits"; missing=0; mkdir -p Art/Fab/houses Art/Fab/snow
need() { local found=(${~1}(N)); (( $#found )) || { echo "  missing: $2"; missing=1; } }
need "Art/Fab/houses/village_houses.glb" "Fantasy Medieval Village Houses, the GLB file, saved as Art/Fab/houses/village_houses.glb"
need "Content/Fab/Fantasy_Medieval_Village_Houses/*BaseColor.uasset" "Fantasy Medieval Village Houses, added to the project from the Fab window (GLB)"
for part in BaseColor Normal Roughness Displacement; do need "Art/Fab/snow/Fresh_Snow_ugkieimdy_*_$part.jpg" "Fresh Snow, the $part JPG, in Art/Fab/snow"; done
need "Content/Fab/Megascans/3D/Snow_Pile_A_xgxhcjxqx/High/*" "Snow Pile A, High quality"
need "Content/Fab/Megascans/3D/Snow_Pile_B_xeslbfbqx/High/*" "Snow Pile B, High quality"
need "Content/Fab/Megascans/3D/Snow_Embankment_uhqffeyfa/High/*" "Snow Embankment, High quality"
need "Content/Fab/Megascans/3D/Street_Cobblestone_sbeuj/Medium/*" "Street Cobblestone, Medium quality"
need "Content/Fab/Megascans/3D/Modular_Wooden_Fence_xfrobaziy/Medium/*" "Modular Wooden Fence, Medium quality"
need "Content/Megaplant_Library/Tree_Norway_Spruce/Tree_Norway_Spruce_01/*" "Norway Spruce"
need "Content/Megaplant_Library/Tree_Nordmann_Fir/Tree_Nordmann_Fir_01/*" "Nordmann Fir (Holiday Edition)"
(( missing )) && { echo "Add them as Docs/FAB_KITS.md says, then run this again."; exit 2; }

echo "4/4 houses, snow and sounds"; python3 Tools/make_houses.py > "$LOG/houses.txt"; unreal assets
echo "Ready. Next: Tools/build_app.sh"
