#!/bin/zsh
# Self-playing boss fights without graphics: two that walk out of the red marks and one that never does. Usage: boss_test.sh [wall-clock limit in seconds=60]
P="${0:A:h:h}"; OUT="$P/Saved/BotTests"; mkdir -p "$OUT"; rm -f "$OUT"/boss_*.log(N)
typeset -a PIDS; source "$P/Tools/app.sh"; NAMES=(careful1 careful2 careless)
for n in $NAMES; do
  FLAG=""; [[ $n == careless ]] && FLAG="-RevoltCareless"
  "$GAME[@]" -nullrhi -nosound -unattended -nosplash -RevoltBot -RevoltBoss $FLAG -benchmark -fps=30 -abslog="$OUT/boss_$n.log" > /dev/null 2>&1 &
  PIDS+=($!)
done
END=$((SECONDS + ${1:-60}))
while (( SECONDS < END )); do
  sleep 1; left=0
  for i in 1 2 3; do
    kill -0 $PIDS[$i] 2>/dev/null || continue
    if grep -qE "ERevoltPhase::(Won|Lost)" "$OUT/boss_$NAMES[$i].log" 2>/dev/null; then kill $PIDS[$i]; else left=1; fi
  done
  (( left )) || break
done
for p in $PIDS; do kill $p 2>/dev/null; done
for n in $NAMES; do
  echo "== $n"; grep -oE "REVOLT (phase|no sound|cannot|the boss).*|Fatal error.*|Assertion.*|Accessed None.*" "$OUT/boss_$n.log" | sort -u -t= -k1,3 | head
  grep -oE "REVOLT bossfight.*" "$OUT/boss_$n.log" | tail -1
  echo "hurt by: $(grep -oE "heroHP=[-0-9]+ .*" "$OUT/boss_$n.log" | awk "{split(\$1,a,\"=\"); if (p != \"\" && a[2] < p) print p-a[2], m; p=a[2]; m=\$5}" | sort | uniq -c | tr "\n" ";")"
  echo "moves: $(grep -oE "away=[-0-9.]+ [A-Za-z]+" "$OUT/boss_$n.log" | awk '{print $2}' | uniq | sort | uniq -c | tr '\n' ' ')"
done
