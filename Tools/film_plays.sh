#!/bin/zsh
# All the gameplay takes for the trailer, one after another
T="${0:A:h}"; export W=2560 H=1440
$T/film_play.sh wheel 5 22 -RevoltCombo=1 -RevoltArm=330 -RevoltLow=25
$T/film_play.sh rush 6 23 -RevoltCombo=2 -RevoltArm=270 -RevoltLow=55
$T/film_play.sh split 6 23 -RevoltCombo=3 -RevoltArm=260 -RevoltLow=60
$T/film_play.sh fling 6 23 -RevoltCombo=4 -RevoltArm=280 -RevoltLow=50
$T/film_play.sh boss 8 36 -RevoltBoss -RevoltArm=430 -RevoltLow=60
echo "all plays filmed"
