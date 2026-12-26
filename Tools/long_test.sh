#!/bin/zsh
# Four copies play whole games back to back, without graphics, and Space starts each next one. Usage: long_test.sh [seconds=60]
P="${0:A:h:h}"; O="$P/Saved/BotTests"; mkdir -p "$O"; rm -f "$O"/long_*.log(N); typeset -a PIDS; source "$P/Tools/app.sh"
for n in careful1 careful2 careful3 careless; do
  F=""; [[ $n == careless ]] && F="-RevoltCareless"
  "$GAME[@]" -nullrhi -nosound -unattended -nosplash -RevoltBot $F -benchmark -fps=30 -abslog="$O/long_$n.log" > /dev/null 2>&1 & PIDS+=($!)
done
sleep ${1:-60}; for p in $PIDS; do kill $p 2>/dev/null; done; sleep 2
for f in "$O"/long_*.log(N); do
  echo "== ${f:t:r}"; grep -oE "phase=ERevoltPhase::(Won|Lost|BossComing|Fighting wave=1 ).*" "$f" | sed 's/ERevoltPhase:://' | awk '{print $1,$2,$3,$4,$5}' | head -${LINES_MAX:-30}
  grep -E "Fatal|Assert|REVOLT no sound|could not be" "$f" | head -3
done
