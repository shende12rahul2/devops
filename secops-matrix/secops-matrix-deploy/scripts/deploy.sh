#!/usr/bin/env bash
# Runs ON the target host (called over SSH by remote-deploy.sh, or by hand).
# Layout in $DEPLOY_DIR: docker-compose.yml  release.env  good.env (last release proven healthy)  failed.env  secrets.env (you create it once, chmod 600)
# Steps: pull -> migrate DB -> up -d -> wait for health. ANY failing step (pull, migrate, up, health) restores the last known-good tags.
set -euo pipefail
ENV_NAME=${1:?usage: deploy.sh <env>}
DIR=${DEPLOY_DIR:-$(cd "$(dirname "$0")/.." && pwd)}
cd "$DIR"
HEALTH_URL=${HEALTH_URL:-}
HEALTH_TIMEOUT=${HEALTH_TIMEOUT:-90}
[ -f secrets.env ] || { echo "ERROR: $DIR/secrets.env missing (needs POSTGRES_USER, POSTGRES_PASSWORD)"; exit 2; }
[ -f "envs/$ENV_NAME.env" ] || { echo "ERROR: envs/$ENV_NAME.env missing"; exit 2; }

dc() { docker compose --env-file "$1" --env-file secrets.env "${@:2}"; }

# good.env = last release that passed its health check (written only on success). Rollback always returns to it,
# so re-deploying a broken release can never poison the rollback target.
cp "envs/$ENV_NAME.env" release.env
# shellcheck disable=SC1091
set -a; . ./release.env; set +a
B=http://127.0.0.1:${PUBLIC_PORT}   # default = every tier, all through the public nginx port (space-separated list allowed)
HEALTH_URL=${HEALTH_URL:-$B/healthz $B/api/risk/matrix $B/risk-engine/healthz}

echo "== [$ENV_NAME] release: frontend=$FRONTEND_TAG node-api=$NODE_API_TAG python-api=$PYTHON_API_TAG proxy=$NGINX_PROXY_TAG db=$DB_MIGRATIONS_TAG"

wait_healthy() {  # $1 = max seconds
  local end=$((SECONDS + $1))
  local u
  for u in $HEALTH_URL; do
    until curl -fsS "$u" >/dev/null 2>&1; do
      [ $SECONDS -ge $end ] && { echo "!! unhealthy: $u"; return 1; }
      sleep 3
    done
  done
}

rollout() {  # NB: set -e is off inside an `if !` call, so every step returns explicitly
  echo "== pull images";            dc release.env pull || return 1
  echo "== start database";         dc release.env up -d --wait postgres || return 1
  echo "== run migrations (before app rollout)"; dc release.env --profile migrate run --rm db-migrate || return 1
  echo "== roll out apps";          dc release.env up -d --remove-orphans --wait --wait-timeout "$HEALTH_TIMEOUT" || return 1
  echo "== wait for $HEALTH_URL (max ${HEALTH_TIMEOUT}s)"
  wait_healthy "$HEALTH_TIMEOUT"
}

if ! rollout; then
  echo "!! deploy failed"
  dc release.env ps || true
  if [ -f good.env ] && ! cmp -s good.env release.env; then
    echo "!! rolling back to last known-good release"
    "$DIR/scripts/rollback.sh" || true
    if wait_healthy "$HEALTH_TIMEOUT"; then echo "!! rollback complete: known-good release is healthy again"
    else echo "!! ROLLBACK ALSO UNHEALTHY: manual intervention needed"; fi
  else
    echo "!! nothing to roll back to (first deploy, or the last good release is the one that just failed)"
  fi
  exit 1
fi
cp release.env good.env
echo "== healthy"; dc release.env ps
docker image prune -f >/dev/null 2>&1 || true
