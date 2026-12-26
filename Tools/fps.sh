#!/bin/zsh
# Frames a second in a real window with extra console commands. Usage: fps.sh "commands" "label"
cd "${0:A:h:h}"; PHOTOS="" CMDS="$1" Tools/photo_test.sh 12 >/dev/null 2>&1
grep -oE "clock=[0-9.]+ frame=[0-9]+" Saved/BotTests/photo.log | sed 's/[a-z=]//g' | awk -v n="$2" 'NR>1{ if(p) s=s sprintf(" %.0f",($2-f)/($1-c)); c=$1;f=$2;p=1} END{print n":"s}'
