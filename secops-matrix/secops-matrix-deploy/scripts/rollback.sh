#!/usr/bin/env bash
# Runs ON the target host. Re-applies the previous release's image tags. (DB migrations are NOT undone: write them backward compatible.)
set -euo pipefail
DIR=${DEPLOY_DIR:-$(cd "$(dirname "$0")/.." && pwd)}
cd "$DIR"
[ -f previous.env ] || { echo "no previous.env: nothing to roll back to"; exit 2; }
mv release.env failed.env && cp previous.env release.env
echo "== rolling back to: $(grep -E '^[A-Z_]+_TAG=' release.env | tr '\n' ' ')"
docker compose --env-file release.env --env-file secrets.env up -d --remove-orphans
