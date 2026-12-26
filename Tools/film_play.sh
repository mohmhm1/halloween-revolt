#!/bin/zsh
# Films the game playing itself, without the score display. Usage: film_play.sh NAME FROM UNTIL [game options...]
# 120 pictures for every second of play go straight into Saved/Trailer/raw/NAME.mkv, so the cut can run at full or half speed; the sounds played are listed in raw/NAME.txt
P="${0:A:h:h}"; N=$1 A=$2 B=$3; shift 3; R="$P/Saved/Trailer/raw"; mkdir -p "$R"; L="$P/Saved/BotTests/play_$N.log"; rm -f "$L" "$R/$N.pipe" "$R/$N.mkv"; mkfifo "$R/$N.pipe"
W=${W:-1920} H=${H:-1080} FLOOR=${FLOOR:-15}
Q="r.ScreenPercentage 100,r.Nanite.Tessellation 0,sg.ShadowQuality 3,sg.GlobalIlluminationQuality 3,sg.ReflectionQuality 3,sg.PostProcessQuality 3,sg.EffectsQuality 3,sg.TextureQuality 3,sg.ViewDistanceQuality 3,r.Streaming.PoolSize 1500,r.MotionBlurQuality 4,r.MotionBlur.Amount 0.6,r.MotionBlur.TargetFPS 60,r.VolumetricFog.GridPixelSize 8,t.MaxFPS 0,r.VSync 0"
"${UE_ROOT:-/Users/Shared/Epic Games/UE_5.9}/Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor" "$P/HalloweenRevolt.uproject" /Game/Revolt/Lvl_Village -game -windowed -ForceRes -ResX=$W -ResY=$H -nosplash -nosound -unattended \
  -benchmark -fps=${RATE:-120} -RevoltFilm="$R/$N.pipe" -RevoltFilmFrom=$A -RevoltFilmUntil=$B -RevoltNoHUD -RevoltBot -ExecCmds="$Q" -abslog="$L" "$@" >/dev/null 2>&1 &
PID=$!; echo $PID > "$P/Saved/BotTests/film_play.pid"
ffmpeg -v error -y -f rawvideo -pix_fmt bgra -s ${W}x$H -r ${RATE:-120} -i "$R/$N.pipe" -vf "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p" -c:v libx264 -preset veryfast -crf ${CRF:-12} -g 30 -colorspace bt709 -color_primaries bt709 -color_trc bt709 "$R/$N.mkv" &
F=$!; END=$((SECONDS + ${LIMIT:-900}))
while kill -0 $PID 2>/dev/null; do sleep 2; (( SECONDS > END || $(df -g / | tail -1 | awk '{print $4}') < FLOOR )) && { echo "stopped early"; kill -9 $PID; kill $F 2>/dev/null; }; done
wait $F; rm -f "$R/$N.pipe"
# moments in seconds of the film: "<seconds> <sound> <loudness> <speed> <distance>" and "<seconds> COMBO <name>"
F0=$(grep -oE "first=[0-9]+" "$L" | cut -d= -f2)
awk -v f0=${F0:-0} -v r=${RATE:-120} '/REVOLT heard/ {sub(/.*REVOLT heard /,""); $1=sprintf("%.3f",($1-f0)/r); print} /REVOLT combo/ {f=$0; sub(/.*frame=/,"",f); n=$0; sub(/.*REVOLT combo /,"",n); sub(/ t=.*/,"",n); printf "%.3f COMBO %s\n",(f-f0)/r,n}' "$L" > "$R/$N.txt"
grep -E "REVOLT film|REVOLT .*(combo|Combo)|Fatal|Assert" "$L" | cut -c1-200 | tail -12; ffprobe -v error -show_entries stream=width,height,nb_read_packets -count_packets -of csv=p=0 "$R/$N.mkv"; ls -la "$R/$N.mkv" | awk '{print $5/1e6" MB"}'
