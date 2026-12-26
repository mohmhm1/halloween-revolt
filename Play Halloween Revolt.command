#!/bin/zsh
# Double-click to play, full screen. Esc opens the menu, where you can quit. Cmd+Q quits at once.
P="${0:A:h}"; APP="$P/Saved/App/Mac/HalloweenRevolt.app/Contents/MacOS/HalloweenRevolt"
if [[ ! -x "$APP" ]]; then echo "The game app is not built yet. Run Tools/build_app.sh first."; exit 1; fi
echo "Starting Halloween Revolt..."
"$APP" -fullscreen -ResX=3024 -ResY=1964 -nosplash >/dev/null 2>&1
