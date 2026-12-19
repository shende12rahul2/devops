# secops-matrix-deploy

Docker Compose release repo. Git is the record of what runs where: `envs/<env>.env` holds the image tags per environment.

| Path | Purpose |
|---|---|
| `docker-compose.yml` | the whole stack: postgres, db-migrate (one-shot), python-api, node-api, frontend, nginx-proxy |
| `envs/*.env` | per-environment tags, registry, port, `DEPLOY_HOST`, `DEPLOY_DIR` (no secrets) |
| `scripts/deploy.sh` | runs on the server: verify signatures, pull, back up DB, migrate, up, health check, auto-rollback |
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
Copy the CI public key to `/opt/secops-matrix/dev/cosign.pub` and install `cosign`: deploy.sh then refuses any image
that our CI did not sign. Without that file it deploys with a warning (lab mode only).

The `deploy` user needs Docker access and an `authorized_keys` entry for the Jenkins SSH key. Docker must be logged in to
the registry (`docker login`). **Docker group membership is root-equivalent**, so give this user nothing else and, once the
flow is stable, restrict the key in `authorized_keys`, for example `from="<jenkins-ip>",no-pty,no-port-forwarding,no-agent-forwarding`.

Database dumps (`pg_dump -Fc`) are written to `backups/` before every migration; the last `BACKUP_KEEP` (7) are kept.
Copy them off the host on a schedule: a backup on the same disk is not a backup.

## Manual deploy / rollback (no Jenkins)
```bash
./scripts/remote-deploy.sh dev              # deploy envs/dev.env to DEPLOY_HOST over SSH
./scripts/remote-deploy.sh dev rollback     # last known-good release
# on the box itself:  cd /opt/secops-matrix/dev && ./scripts/deploy.sh dev
```
Leave `DEPLOY_HOST=` empty in an env file to deploy onto the machine you run the script on.

**Never change a server by hand** (no `docker compose up` with edited tags, no edited env files on the box). A manual
deploy still goes through a commit to `envs/<env>.env` and this script, so git stays the true record.
