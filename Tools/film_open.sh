#!/bin/zsh
# Opens this project in Unreal with the film tools and the connection that Tools/mcp.py uses. It needs about 18 GB, so close it before filming.
P="${0:A:h:h}"
nohup "${UE_ROOT:-/Users/Shared/Epic Games/UE_5.9}/Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor" "$P/HalloweenRevolt.uproject" /Game/Revolt/Lvl_Village -EnablePlugins=MovieRenderPipeline,SequencerScripting,LevelSequenceEditor,AnimationAssistantToolset,MovieRenderPipelineToolset \
  -ModelContextProtocolStartServer -ModelContextProtocolPort=8011 -nosplash -nosound -unattended -abslog="$P/Saved/BotTests/film_editor.log" >/dev/null 2>&1 &
echo $! > "$P/Saved/BotTests/film_editor.pid"
for i in {1..45}; do sleep 2; python3 "$P/Tools/mcp.py" list >/dev/null 2>&1 && { echo "ready"; exit 0; }; done; echo "not ready"; exit 1
