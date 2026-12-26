#!/bin/bash
# Talks to kie.ai, the paid service that runs the 3D model maker. Needs your own key: export KIE_API_KEY=... (never save it in this folder)
#   kie.sh upload FILE                     prints a temporary address for the file
#   kie.sh run ASK.json OUT [seconds=900]  starts the job, waits, and saves the first result
set -u
[ -n "${KIE_API_KEY:-}" ] || { echo "KIE_API_KEY is not set"; exit 1; }
field() { python3 -c 'import json,sys
d=json.load(sys.stdin).get("data") or {}
for k in sys.argv[1].split("."): d=(json.loads(d) if isinstance(d,str) and d[:1] in "{[" else d); d=d[int(k)] if isinstance(d,list) else (d or {}).get(k,"")
print(d or "")' "$1" 2>/dev/null; }
case "${1:-}" in
  upload) curl -s -X POST https://kieai.redpandaai.co/api/file-stream-upload -H "Authorization: Bearer $KIE_API_KEY" -F "file=@$2" -F uploadPath=halloween-revolt | field downloadUrl ;;
  run) answer=$(curl -s -X POST https://api.kie.ai/api/v1/jobs/createTask -H "Authorization: Bearer $KIE_API_KEY" -H 'Content-Type: application/json' --data-binary "@$2")
    task=$(printf '%s' "$answer" | field taskId); [ -n "$task" ] || { echo "refused: $answer"; exit 1; }
    end=$(( $(date +%s) + ${4:-900} ))
    while [ "$(date +%s)" -lt "$end" ]; do
      sleep 5; now=$(curl -sf -H "Authorization: Bearer $KIE_API_KEY" "https://api.kie.ai/api/v1/jobs/recordInfo?taskId=$task") || continue
      case "$(printf '%s' "$now" | field state)" in
        success) curl -sL "$(printf '%s' "$now" | field resultJson.resultUrls.0)" -o "$3"; echo "credits used: $(printf '%s' "$now" | field creditsConsumed)"; exit 0 ;;
        fail) echo "failed: $(printf '%s' "$now" | field failMsg)"; exit 1 ;;
      esac
    done; echo "still running after the time limit: task $task"; exit 2 ;;
  *) echo "usage: kie.sh upload FILE | run ASK.json OUT [seconds]"; exit 1 ;;
esac
