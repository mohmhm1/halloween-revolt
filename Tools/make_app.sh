#!/bin/zsh
# Puts the finished app in Saved/App after a build (Tools/build_app.sh runs the whole thing)
cd "${0:A:h:h}"; rm -rf Saved/App; mkdir -p Saved/App/Mac
cp -cR Saved/StagedBuilds/Mac/HalloweenRevolt.app Saved/App/Mac/ || exit 1
# Without this mark macOS draws the game at quarter detail and enlarges it
plutil -replace NSHighResolutionCapable -bool true Saved/App/Mac/HalloweenRevolt.app/Contents/Info.plist
codesign --force --deep -s - Saved/App/Mac/HalloweenRevolt.app 2>&1 | tail -2
codesign --verify Saved/App/Mac/HalloweenRevolt.app && du -sh Saved/App
