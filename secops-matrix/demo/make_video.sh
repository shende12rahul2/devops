#!/usr/bin/env bash
# Re-run the real flow and re-record the video. Needs: git, pre-commit, ruff, pytest, bandit, kustomize, node+playwright, ffmpeg.
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd); W=${DEMO_WORKDIR:-/tmp/secops-demo}; OUT=${OUT:-$HERE/secops-matrix-dev-to-deploy.mp4}
DEMO_WORKDIR=$W "$HERE/run_demo.sh" > "$W.log" 2>&1
sed -e "s#$W#~/work#g" -e "s#$HERE#./demo#g" "$W.log" > "$W.clean.log"
python3 - "$W.clean.log" "$HERE/player.html" "$W.html" <<'PY'
import sys; log,tpl,out=sys.argv[1:]
open(out,'w').write(open(tpl).read().replace('__LOG__',open(log).read().replace('</script','<\\/script')))
PY
rm -rf "$W.vid"; mkdir -p "$W.vid"
WEBM=$(node "$HERE/record.js" "$W.html" "$W.vid" | tail -1)
ffmpeg -loglevel error -y -i "$WEBM" -c:v libx264 -preset slow -crf 24 -pix_fmt yuv420p -movflags +faststart "$OUT"
echo "video: $OUT"
