#!/bin/zsh
# Turns a front and a back picture in Art/Generated into a textured 3D model on kie.ai. This SPENDS MONEY (about $0.63 a model at high quality).
# Usage: make_model.sh NAME FRONT.jpg BACK.jpg [triangles=60000]
P="${0:A:h:h}"; cd "$P/Art/Generated"; K="$P/Tools/kie.sh"; T=$(mktemp -d)
F=$("$K" upload "$PWD/$2"); B=$("$K" upload "$PWD/$3"); [[ $F == http* && $B == http* ]] || { echo "upload failed: $F $B"; exit 1; }
python3 - "$F" "$B" "${4:-60000}" > $T/ask.json <<'J'
import json, sys
print(json.dumps({"model": "bytedance/seed3d-3-0-image-to-3d", "input": {"front_image_url": sys.argv[1], "back_image_url": sys.argv[2],
      "geometry_quality": "high", "texture": True, "texture_resolution": "4k", "file_format": "glb", "face_count": int(sys.argv[3])}}))
J
"$K" run $T/ask.json "$T/$1.zip" 900 && mkdir $T/un && unzip -qo "$T/$1.zip" -d $T/un && mv $T/un/*.glb "$PWD/$1.glb" && ls -la "$1.glb"
