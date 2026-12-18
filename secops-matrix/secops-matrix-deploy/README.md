# secops-matrix-deploy

Docker Compose release repo. Git is the record of what runs where: `envs/<env>.env` holds the image tags per environment.

| Path | Purpose |
|---|---|
| `docker-compose.yml` | the whole stack: postgres, db-migrate (one-shot), python-api, node-api, frontend, nginx-proxy |
| `envs/*.env` | per-environment tags, registry, port, `DEPLOY_HOST`, `DEPLOY_DIR` (no secrets) |
| `scripts/deploy.sh` | runs on the server: pull, migrate, up, health check, auto-rollback on failure |
| `scripts/rollback.sh` | runs on the server: re-apply `good.env` (the last release that passed its health check) |
| `scripts/remote-deploy.sh` | ships files over SSH and runs the above; used by Jenkins **and** by hand |
| `Jenkinsfile` | `deployPipeline()` from the shared library |

## One-time per server
```bash
sudo mkdir -p /opt/secops-matrix/dev && sudo chown deploy: /opt/secops-matrix/dev
cat > /opt/secops-matrix/dev/secrets.env <<'S'
POSTGRES_USER=secops
POSTGRES_PASSWORD=change-me
S
chmod 600 /opt/secops-matrix/dev/secrets.env
```
The `deploy` user needs Docker access and an `authorized_keys` entry for the Jenkins SSH key. Docker must be logged in to the registry (`docker login`).

## Manual deploy / rollback (no Jenkins)
```bash
./scripts/remote-deploy.sh dev              # deploy envs/dev.env to DEPLOY_HOST over SSH
./scripts/remote-deploy.sh dev rollback     # last known-good release
# on the box itself:  cd /opt/secops-matrix/dev && ./scripts/deploy.sh dev
```
Leave `DEPLOY_HOST=` empty in an env file to deploy onto the machine you run the script on.
