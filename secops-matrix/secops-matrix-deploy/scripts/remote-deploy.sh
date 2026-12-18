#!/usr/bin/env bash
# From a laptop OR Jenkins:  ./scripts/remote-deploy.sh <env> [rollback]
# Ships compose file + scripts + that env's release file to DEPLOY_HOST over SSH and runs deploy.sh there.
# Manual deploys and Jenkins deploys are the same code path on purpose.
set -euo pipefail
ENV_NAME=${1:?usage: remote-deploy.sh <dev|staging|prod> [rollback]}
ACTION=${2:-deploy}
cd "$(cd "$(dirname "$0")/.." && pwd)"
set -a; . "envs/$ENV_NAME.env"; set +a
SSH_OPTS=${SSH_OPTS:--o BatchMode=yes -o StrictHostKeyChecking=accept-new -o ConnectTimeout=10}

if [ -z "${DEPLOY_HOST:-}" ]; then            # local mode: same machine
  mkdir -p "$DEPLOY_DIR/envs" "$DEPLOY_DIR/scripts"
  cp docker-compose.yml "$DEPLOY_DIR/"; cp "envs/$ENV_NAME.env" "$DEPLOY_DIR/envs/"; cp scripts/*.sh "$DEPLOY_DIR/scripts/"
  DEPLOY_DIR="$DEPLOY_DIR" "$DEPLOY_DIR/scripts/$([ "$ACTION" = rollback ] && echo rollback || echo deploy).sh" "$ENV_NAME"
  exit
fi

# shellcheck disable=SC2086
ssh $SSH_OPTS "$DEPLOY_HOST" "mkdir -p '$DEPLOY_DIR/envs' '$DEPLOY_DIR/scripts'"
tar czf - docker-compose.yml "envs/$ENV_NAME.env" scripts | ssh $SSH_OPTS "$DEPLOY_HOST" "tar xzf - -C '$DEPLOY_DIR'"
SCRIPT=$([ "$ACTION" = rollback ] && echo rollback || echo deploy)
ssh $SSH_OPTS "$DEPLOY_HOST" "DEPLOY_DIR='$DEPLOY_DIR' '$DEPLOY_DIR/scripts/$SCRIPT.sh' '$ENV_NAME'"
