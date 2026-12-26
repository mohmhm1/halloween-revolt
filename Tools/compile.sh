#!/bin/zsh
# Compiles the game's code for the editor. Nothing of this project may be running. Everything it says is kept in Saved/BotTests/compile.log
P="${0:A:h:h}"; mkdir -p "$P/Saved/BotTests"; "${UE_ROOT:-/Users/Shared/Epic Games/UE_5.9}/Engine/Build/BatchFiles/Mac/Build.sh" HalloweenRevoltEditor Mac Development -project="$P/HalloweenRevolt.uproject" -waitmutex -NoHotReload 2>&1 | tee "$P/Saved/BotTests/compile.log" | grep -E "error:|Result"
