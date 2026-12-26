# Used by the test scripts: GAME is the standalone app if it is built, otherwise the slower editor version (or set EDITOR_RUN=1)
GAME_BIN=("$P"/Saved/App/Mac/HalloweenRevolt*.app/Contents/MacOS/*(N.x))
if (( $#GAME_BIN )) && [[ -z "$EDITOR_RUN" ]]; then GAME=("$GAME_BIN[1]"); else
  GAME=("${UE_ROOT:-/Users/Shared/Epic Games/UE_5.9}/Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor" "$P/HalloweenRevolt.uproject" /Game/Revolt/Lvl_Village -game); fi
