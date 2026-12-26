#!/bin/zsh
# Self-playing fight in a real game window, with photos. Usage: photo_test.sh [seconds of play=45]
P="${0:A:h:h}"; OUT="$P/Saved/BotTests"; mkdir -p "$OUT"
rm -f "$OUT/photo.log"
find "$P/Saved/Screenshots" -name "RevoltBot_*.png" -delete 2>/dev/null
source "$P/Tools/app.sh"; "$GAME[@]" ${MODE:--windowed} -ResX=${RX:-1280} -ResY=${RY:-720} \
  -nosplash -unattended -RevoltBot ${=EXTRA} ${=PHOTOS--RevoltPhotos} -ExecCmds="${CMDS:-}" -abslog="$OUT/photo.log" > /dev/null 2>&1 &
PID=$!; START=0; END=$((SECONDS + ${1:-45} + 60))
while kill -0 $PID 2>/dev/null && (( SECONDS < END )); do
  sleep 1
  if (( !START )) && grep -q "phase=ERevoltPhase::Fighting" "$OUT/photo.log" 2>/dev/null; then START=1; END=$((SECONDS + ${1:-45})); fi
done
footprint $PID 2>/dev/null | grep Footprint; kill $PID 2>/dev/null; grep -oE "REVOLT (phase|picture).*|Fatal error.*|Assertion.*" "$OUT/photo.log"; find "$P/Saved" -name "RevoltBot_*.png" | sort
