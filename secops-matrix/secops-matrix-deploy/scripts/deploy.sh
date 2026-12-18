#!/usr/bin/env bash
# Runs ON the target host (called over SSH by remote-deploy.sh, or by hand).
# Layout in $DEPLOY_DIR: docker-compose.yml  release.env  previous.env  secrets.env (you create it once, chmod 600)
# Steps: pull -> migrate DB -> up -d -> wait for health -> on failure restore previous tags.
set -euo pipefail
ENV_NAME=${1:?usage: deploy.sh <env>}
DIR=${DEPLOY_DIR:-$(cd "$(dirname "$0")/.." && pwd)}
cd "$DIR"
HEALTH_URL=${HEALTH_URL:-}
HEALTH_TIMEOUT=${HEALTH_TIMEOUT:-90}
[ -f secrets.env ] || { echo "ERROR: $DIR/secrets.env missing (needs POSTGRES_USER, POSTGRES_PASSWORD)"; exit 2; }
[ -f "envs/$ENV_NAME.env" ] || { echo "ERROR: envs/$ENV_NAME.env missing"; exit 2; }

dc() { docker compose --env-file "$1" --env-file secrets.env "${@:2}"; }

# remember what is running so rollback is one command
[ -f release.env ] && cp release.env previous.env
cp "envs/$ENV_NAME.env" release.env
# shellcheck disable=SC1091
set -a; . ./release.env; set +a
HEALTH_URL=${HEALTH_URL:-http://127.0.0.1:${PUBLIC_PORT}/healthz}

echo "== [$ENV_NAME] release: frontend=$FRONTEND_TAG node-api=$NODE_API_TAG python-api=$PYTHON_API_TAG proxy=$NGINX_PROXY_TAG db=$DB_MIGRATIONS_TAG"
echo "== pull images";            dc release.env pull
echo "== start database";         dc release.env up -d --wait postgres
echo "== run migrations (before app rollout)"; dc release.env --profile migrate run --rm db-migrate
echo "== roll out apps";          dc release.env up -d --remove-orphans

echo "== wait for $HEALTH_URL (max ${HEALTH_TIMEOUT}s)"
end=$((SECONDS + HEALTH_TIMEOUT))
until curl -fsS "$HEALTH_URL" >/dev/null 2>&1; do
  if [ $SECONDS -ge $end ]; then
    echo "!! health check failed"
    dc release.env ps || true
    if [ -f previous.env ]; then echo "!! rolling back to previous release"; "$DIR/scripts/rollback.sh"; fi
    exit 1
  fi
  sleep 3
done
echo "== healthy"; dc release.env ps
docker image prune -f >/dev/null 2>&1 || true
