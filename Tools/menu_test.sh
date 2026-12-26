#!/bin/zsh
# Presses the menu keys in the real full-screen game, then checks the game really closes. Usage: menu_test.sh 1|2|3  (1 mouse, 2 arrow keys, 3 Cmd+Q)
P="${0:A:h:h}"; OUT="$P/Saved/BotTests/menu_$1.log"; rm -f "$OUT"; source "$P/Tools/app.sh"
"$GAME[@]" -fullscreen -nosplash -unattended -RevoltMenu=$1 ${=EXTRA} -abslog="$OUT" > /dev/null 2>&1 &
PID=$!; END=$((SECONDS + 40)); while kill -0 $PID 2>/dev/null && (( SECONDS < END )); do sleep .5; done
grep -oE "REVOLT (menu|quit|phase|sounds).*|Fatal.*" "$OUT"
if kill -0 $PID 2>/dev/null; then echo "FAIL: still running"; kill $PID; else wait $PID; echo "PASS: closed by itself, exit code $?"; fi
