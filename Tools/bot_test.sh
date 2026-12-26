#!/bin/zsh
# Self-playing test, no graphics. Usage: bot_test.sh [runs=2] [wall-clock limit in seconds=90]
P="${0:A:h:h}"; OUT="$P/Saved/BotTests"; mkdir -p "$OUT"; rm -f "$OUT"/bot*.log(N)
typeset -a PIDS; source "$P/Tools/app.sh"
for i in {1..${1:-2}}; do
  "$GAME[@]" -nullrhi -nosound \
    -unattended -nosplash -RevoltBot -benchmark -fps=30 -abslog="$OUT/bot$i.log" > /dev/null 2>&1 &
  PIDS+=($!)
done
END=$((SECONDS + ${2:-90}))
while (( SECONDS < END )); do
  sleep 2; left=0
  for i in {1..$#PIDS}; do
    if kill -0 $PIDS[$i] 2>/dev/null; then
      if grep -qE "ERevoltPhase::(Won|Lost)" "$OUT/bot$i.log" 2>/dev/null; then kill $PIDS[$i]; else left=1; fi
    fi
  done
  (( left )) || break
done
for p in $PIDS; do kill $p 2>/dev/null; done
for i in {1..$#PIDS}; do
  echo "== run $i"
  grep -E "REVOLT|Fatal|Assert|Accessed None|LogScript: Warning|NavMesh:|StateTree.*(Error|Warning)" "$OUT/bot$i.log" | cut -c1-240 | awk '!seen[substr($0,32)]++' | head -${LINES_MAX:-25}
done
