#!/bin/zsh
# Makes the standalone game. Close the project in Unreal first. (Never add -iterate: the app then misses shaders and crashes.)
P="${0:A:h:h}"; LOG="$P/Saved/BotTests/app_build.log"; mkdir -p "${LOG:h}"
"${UE_ROOT:-/Users/Shared/Epic Games/UE_5.9}/Engine/Build/BatchFiles/RunUAT.sh" BuildCookRun -project="$P/HalloweenRevolt.uproject" -noP4 -platform=Mac -clientconfig=Development -build -cook \
  -map=/Game/Revolt/Lvl_Village -stage -pak -iostore -compressed -unattended -utf8output -NoHotReload > "$LOG" 2>&1 || { grep -E "Error" "$LOG" | head; exit 1; }
"$P/Tools/make_app.sh"
