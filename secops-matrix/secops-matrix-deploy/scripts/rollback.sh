#!/usr/bin/env bash
# Runs ON the target host. Re-applies the last known-good release (good.env, written by deploy.sh only after a passing health check). (DB migrations are NOT undone: write them backward compatible.)
set -euo pipefail
DIR=${DEPLOY_DIR:-$(cd "$(dirname "$0")/.." && pwd)}
cd "$DIR"
[ -f good.env ] || { echo "no good.env: nothing to roll back to"; exit 2; }
{ [ -f release.env ] && mv release.env failed.env; } || true; cp good.env release.env
# compose lets shell variables beat --env-file: drop the failed release's exported tags, load the good ones
set -a; . ./release.env; set +a
echo "== rolling back to: $(grep -E '^[A-Z_]+_TAG=' release.env | tr '\n' ' ')"
docker compose --env-file release.env --env-file secrets.env up -d --remove-orphans --wait --wait-timeout "${HEALTH_TIMEOUT:-90}"
