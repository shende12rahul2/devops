# Secops-matrix: multi-repo reference project (Jenkins + Docker Compose over SSH)

Security risk-matrix app: React + Node + Python + Postgres behind an nginx reverse proxy.
**CI and CD both run in Jenkins from one shared library.** Deployment is plain Docker Compose on a Linux host, reached over SSH (or run by hand). No Kubernetes, no Argo CD.

Each top-level folder is meant to be its own Git repository.

| Repo | Contents | Jenkinsfile |
|---|---|---|
| `jenkins-shared-library` | All pipeline logic (`vars/*.groovy`) | n/a |
| `secops-matrix-frontend` | React UI + static nginx image | `standardPipeline(name:'frontend', type:'react')` |
| `secops-matrix-node-api` | Express API, system of record for findings | `standardPipeline(name:'node-api', type:'node')` |
| `secops-matrix-python-api` | FastAPI risk-scoring engine, pre-commit hooks | `standardPipeline(name:'python-api', type:'python')` |
| `secops-matrix-nginx-proxy` | Public reverse proxy config + image | `standardPipeline(name:'nginx-proxy', type:'nginx')` |
| `secops-matrix-db` | Flyway migrations | `standardPipeline(name:'db-migrations', type:'db')` |
| `secops-matrix-deploy` | `docker-compose.yml`, `envs/*.env` (tags per env), deploy/rollback scripts | `deployPipeline()` |

A new project = a new repo + a 2-line Jenkinsfile.

## Runtime (one Docker host per environment)

```
Browser -> host:PUBLIC_PORT -> nginx-proxy -+-> frontend   (React static)
                                            +-> node-api   -> postgres   (internal network, no outside route)
                                            |        '-> python-api (risk score)
                                            '-> /risk-engine/ -> python-api
```

## Delivery flow

```
git commit  -> pre-commit hooks (secrets, lint, tests, conventional message)
git push    -> Jenkins multibranch: standardPipeline
                 gitleaks -> tests -> Semgrep + Trivy fs -> build -> Trivy image
                 (main only) push + SBOM + cosign sign
                 (main only) bumpTag: edits envs/dev.env in the deploy repo   [commit = audit trail]
                 (main only) triggers deploy job: ACTION=deploy ENV=dev
deploy job (deploy repo, deployPipeline):
                 validate -> scripts/remote-deploy.sh dev
                     tar+ssh the compose file and scripts to DEPLOY_HOST
                     on the host, deploy.sh: pull -> start DB -> run migrations -> up -d -> health check
                     health check fails -> automatic rollback to previous.env
promote:  Jenkins "deploy" job, ACTION=promote ENV=staging  (copies dev tags -> staging, commits, deploys)
          ACTION=promote ENV=prod -> waits for release-managers approval first
rollback: ACTION=rollback ENV=prod   or by hand:  ./scripts/remote-deploy.sh prod rollback
```

Rules: app pipelines may only change `envs/dev.env`. The same image tag moves dev -> staging -> prod (nothing is rebuilt). Manual and Jenkins deploys run the identical script, so "deploy by hand" is always available.

## One-time setup

1. **Jenkins**: register the library (see its README), add credentials `registry-creds`, `cosign-key`, `cosign-password`, `deploy-repo-ssh` (git), `deploy-ssh` (SSH key for the `deploy` user). Agents need docker, git, ssh, gitleaks, semgrep, trivy, syft, cosign. Create multibranch jobs per repo, and a job `secops-matrix-deploy/main` for the deploy repo.
2. **Each target host**: Docker + Compose v2, a `deploy` user in the `docker` group with the Jenkins public key, `docker login` to the registry, and `/opt/secops-matrix/<env>/secrets.env` (see `secops-matrix-deploy/README.md`).
3. Edit `envs/*.env`: `REGISTRY`, `DEPLOY_HOST`, `DEPLOY_DIR`, `PUBLIC_PORT`. Leave `DEPLOY_HOST=` empty to deploy onto the machine you run the script on.
4. Put TLS in front of `nginx-proxy` (host nginx/Caddy/cloud LB) for staging and prod.

## Try the deploy flow without Jenkins (needs Docker + a registry holding the images)

```bash
cd secops-matrix-deploy
# local single-machine mode: DEPLOY_HOST empty
sed -i 's/^DEPLOY_HOST=.*/DEPLOY_HOST=/; s#^DEPLOY_DIR=.*#DEPLOY_DIR=$HOME/secops-dev#' envs/dev.env
mkdir -p ~/secops-dev && printf 'POSTGRES_USER=secops\nPOSTGRES_PASSWORD=localdev\n' > ~/secops-dev/secrets.env
./scripts/remote-deploy.sh dev && curl localhost:8081/healthz
```

## What was verified

- Python API tests pass; Node syntax checks; deploy-repo YAML parses.
- `secops-matrix-deploy/test/test_deploy.sh` passes: ordering (pull, DB, migrate, up), health-gated success, automatic rollback on a failed health check, manual rollback, refusal without `secrets.env`. It uses a **stubbed `docker`**, so it proves script logic, not container behaviour.
- **Not yet run anywhere:** `docker compose config/up`, image builds, the Jenkins Groovy, SSH to a real host. The first run on your system is the real shakedown.

`demo/OUTDATED-gitops-argocd-walkthrough.mp4` was recorded before the switch and still shows Argo CD and Kustomize. The commit, hooks, CI and merge parts are still accurate; steps 7 to 10 are not.

## Consultant lens

- **Why Compose + SSH:** the cheapest thing that is still repeatable and auditable: one script, one tag file in Git, health-gated with auto-rollback. Fits 1 to a few hosts.
- **Limits:** single host means no zero-downtime rolling updates (a few seconds of restart per service) and no auto-healing if the host dies. Move to Swarm or Kubernetes when you need either.
- **Risk:** Jenkins holds an SSH key into every host. Use a dedicated `deploy` user, restrict it to Docker, one key per environment, and require approval for prod (already enforced).
- **Cost:** no cluster, no Argo. Cost is the VMs plus Jenkins agents; Postgres in a container is fine for dev/staging, use a managed or backed-up DB for prod.
