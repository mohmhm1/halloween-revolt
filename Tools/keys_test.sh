#!/bin/zsh
# Presses real keys in a real window: start, steer, slash, dodge. Usage: keys_test.sh [width height]
P="${0:A:h:h}"; OUT="$P/Saved/BotTests/keys.log"; mkdir -p "${OUT:h}"; rm -f "$OUT"
source "$P/Tools/app.sh"; "$GAME[@]" ${MODE:--windowed} -ResX=${1:-1280} -ResY=${2:-720} \
  -nosplash -unattended -RevoltKeys ${=EXTRA} -abslog="$OUT" > /dev/null 2>&1 &
PID=$!; END=$((SECONDS + 80))
while kill -0 $PID 2>/dev/null && (( SECONDS < END )); do sleep 1; grep -q "REVOLT keys end" "$OUT" 2>/dev/null && { sleep 6; footprint $PID 2>/dev/null | grep Footprint; sysctl vm.swapusage; break; }; done
kill $PID 2>/dev/null; grep -oE "REVOLT (keys|phase|picture).*|Fatal error.*|Assertion.*" "$OUT"
