#!/bin/zsh
# PREP="Tools/x.py" runs another script first. Rebuilds the named story shots (or all) in the editor, closes it, and films rough frames of them. film_look.sh [shot ...]
P="${0:A:h:h}"; cd "$P"; print -l $@ > Saved/BotTests/film_only.txt; Tools/film_open.sh
for f in ${=PREP} Tools/film_setup.py Tools/film.py; do for i in {1..12}; do python3 Tools/mcp.py py $f > Saved/BotTests/film_out.txt; grep -q "slow task" Saved/BotTests/film_out.txt || break; sleep 3; done; head -c 300 Saved/BotTests/film_out.txt; done
grep -A6 FAILED Saved/BotTests/film.txt; kill $(cat Saved/BotTests/film_editor.pid); sleep 3
for s in ${@:-$(ls Saved/Trailer/look)}; do rm -rf "Saved/Trailer/look/$s"; done; Tools/film_render.sh look; echo done
