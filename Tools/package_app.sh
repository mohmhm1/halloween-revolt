#!/bin/zsh
# Makes the version of the game that other people can download: "Halloween Revolt.app" (or your own APP_NAME) in a zip, in Saved/Release.
# The app keeps the path of the folder it was built in, with your user name: build in a folder such as /Users/Shared if that matters.
# Close the project in Unreal first. Usage: package_app.sh [VERSION=1.0] ; SKIP_BUILD=1 repacks the last build.
set -e
P="${0:A:h:h}"; UE="${UE_ROOT:-/Users/Shared/Epic Games/UE_5.9}"; V="${1:-1.0}"; NAME="${APP_NAME:-Halloween Revolt}"; LOG="$P/Saved/BotTests/ship.log"; mkdir -p "${LOG:h}"
if [[ -z "$SKIP_BUILD" ]]; then
  # Shipping, not Development: Epic's licence only allows sharing builds without the editor and developer parts
  "$UE/Engine/Build/BatchFiles/RunUAT.sh" BuildCookRun -project="$P/HalloweenRevolt.uproject" -noP4 -platform=Mac -clientconfig=Shipping -build -cook \
    -map=/Game/Revolt/Lvl_Village -stage -pak -iostore -compressed -nodebuginfo -unattended -utf8output -NoHotReload > "$LOG" 2>&1 || { grep -E "Error" "$LOG" | head; exit 1; }
fi
OUT="$P/Saved/Release"; APP="$OUT/$NAME/$NAME.app"; rm -rf "$OUT"; mkdir -p "$OUT/$NAME"
cp -cR "$P/Saved/StagedBuilds/Mac/HalloweenRevolt-Mac-Shipping.app" "$APP"; I="$APP/Contents/Info.plist"; R="$APP/Contents/Resources"
plutil -replace CFBundleName -string "$NAME" "$I"; plutil -replace CFBundleDisplayName -string "$NAME" "$I"
plutil -replace CFBundleIdentifier -string "${BUNDLE_ID:-com.example.halloweenrevolt}" "$I"
plutil -replace CFBundleShortVersionString -string "$V" "$I"; plutil -replace CFBundleVersion -string "$V" "$I"
plutil -replace NSHighResolutionCapable -bool true "$I"   # without it macOS draws the game at quarter detail and enlarges it
plutil -remove NSAppTransportSecurity "$I" 2>/dev/null || true; plutil -remove CFBundleIconName "$I" 2>/dev/null || true; rm -f "$R/Assets.car"
T=$(mktemp -d)/AppIcon.iconset; mkdir "$T"
for s in 16 32 128 256 512; do sips -z $s $s "$P/Art/App/icon.png" --out "$T/icon_${s}x${s}.png" >/dev/null; sips -z $((2*s)) $((2*s)) "$P/Art/App/icon.png" --out "$T/icon_${s}x${s}@2x.png" >/dev/null; done
iconutil -c icns "$T" -o "$R/AppIcon.icns"
cp "$P/Art/App/LICENCE.txt" "$R/"; cp "$P/Art/App/LICENCE.txt" "$P/Art/App/READ ME FIRST.txt" "$OUT/$NAME/"
xattr -cr "$APP"; printf '<?xml version="1.0" encoding="UTF-8"?>\n<plist version="1.0"><dict><key>com.apple.security.app-sandbox</key><true/></dict></plist>\n' > "$T/../ent.plist"   # the game runs in Apple's sandbox
for f in "$APP"/**/*.dylib(N.); do codesign --force -s "${SIGN_AS:--}" "$f" 2>/dev/null; done; codesign --force -s "${SIGN_AS:--}" --entitlements "$T/../ent.plist" "$APP"; codesign --verify --deep --strict "$APP"
[[ -n "$NO_ZIP" ]] || (cd "$OUT" && ditto -c -k --norsrc --keepParent "$NAME" "${NAME// /}-$V-mac.zip"); for z in "$OUT"/*.zip(N); do ls -la "$z"; shasum -a 256 "$z"; done
