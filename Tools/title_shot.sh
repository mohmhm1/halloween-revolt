#!/bin/zsh
# Opens the game with no test player and photographs the title screen
P="${0:A:h:h}"; find "$P/Saved/Screenshots" -name "RevoltBot_*.png" -delete 2>/dev/null
"${UE_ROOT:-/Users/Shared/Epic Games/UE_5.9}/Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor" "$P/HalloweenRevolt.uproject" /Game/Revolt/Lvl_Village -game -windowed -ResX=1280 -ResY=720 -nosplash -unattended -RevoltPhotos >/dev/null 2>&1 &
PID=$!; for i in {1..50}; do sleep 1; n=$(find "$P/Saved/Screenshots" -name "RevoltBot_*.png" | wc -l); (( n >= 3 )) && break; done; kill $PID; find "$P/Saved/Screenshots" -name "RevoltBot_*.png" | sort | tail -1
