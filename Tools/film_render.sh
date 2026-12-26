#!/bin/zsh
# Films what Tools/film.py made. Usage: film_render.sh look|film
# look: rough pictures of the whole queue in Saved/Trailer/look/<shot>/
# film: finished shots in Saved/Trailer/shots/<shot>.mkv, one start of Unreal for each so memory never holds two villages. Run it again to film what is missing.
P="${0:A:h:h}"; W=${1:-look}; R="$P/Saved/Trailer"; B="$P/Saved/BotTests"; FLOOR=${FLOOR:-15}  # GB that must stay free on the disk
U="${UE_ROOT:-/Users/Shared/Epic Games/UE_5.9}/Engine/Binaries/Mac"
space() { df -g / | tail -1 | awk '{print $4}'; }
run() {  # queue, log, extra options
  local q=$1 l=$2; shift 2; rm -f "$l"
  "$U/UnrealEditor.app/Contents/MacOS/UnrealEditor" "$P/HalloweenRevolt.uproject" /Game/Revolt/Lvl_Village -game -EnablePlugins=MovieRenderPipeline \
    -MoviePipelineConfig="/Game/Trailer/$q.$q" -windowed -ResX=1280 -ResY=720 -nosplash -nosound -unattended "$@" -abslog="$l" >/dev/null 2>&1 &
  PID=$!; echo $PID > "$B/film_render.pid"
  while kill -0 $PID 2>/dev/null; do sleep 2; (( $(space) < FLOOR )) && { echo "stopped: $(space) GB free is under $FLOOR"; kill -9 $PID; }; done
  wait $PID; local r=$?; grep -E "Fatal|LogMovie.*(Error|Warning)|failed" "$l" | grep -v "tearing down" | cut -c1-220 | sort | uniq -c | head -6; return $r
}
if [[ $W != film ]]; then run Q_Look "$B/film_render_look.log" -notexturestreaming; echo "exit $?"; exit; fi
mkdir -p "$R/shots" "$R/film"; rm -rf "$R"/film/*(N); TODO=(); for s in $(grep -oE '^    "S[0-9]+_[a-z]+"' "$P/Tools/film_shots.py" | tr -d ' "'); do [[ -f "$R/shots/$s.mkv" ]] || TODO+=($s); done
(( $#TODO )) || { echo "every shot is filmed"; exit 0; }
NEED=0; for s in $TODO; do [[ -f "$P/Content/Trailer/Q_$s.uasset" ]] || NEED=1; done
if (( NEED )); then
  "$U/UnrealEditor-Cmd" "$P/HalloweenRevolt.uproject" -run=pythonscript -script="$P/Tools/film_queue.py" -EnablePlugins=MovieRenderPipeline -nosound -unattended -nullrhi -abslog="$B/film_queue.log" >/dev/null 2>&1
fi
for s in $TODO; do [[ -f "$P/Content/Trailer/Q_$s.uasset" ]] || { echo "$s is not queued: run film_look.sh $TODO first"; exit 1; }; done
for s in $TODO; do
  for i in {1..20}; do (( $(space) >= FLOOR + 3 )) && break; sleep 3; done  # let the last run's memory go first
  (( $(space) < FLOOR + 3 )) && { echo "not started $s: $(space) GB free"; exit 1; }
  T0=$SECONDS; ok=0
  for try in 1 2 3; do rm -rf "$R/film/$s"; run Q_$s "$B/film_$s.log" && { ok=1; break; }; echo "$s: try $try cut short"; sleep 25; done
  (( ok )) || { echo "$s did not finish"; exit 1; }
  ffmpeg -v error -y -framerate 30 -i "$R/film/$s/%04d.png" -c:v libx264 -preset fast -crf 9 -pix_fmt yuv444p10le "$R/film/$s.mkv" </dev/null && mv "$R/film/$s.mkv" "$R/shots/" && rm -r "$R/film/$s" && echo "packed $s in $((SECONDS - T0)) s, $(space) GB free" || { echo "$s gave no pictures"; exit 1; }
done
echo "all filmed"
