# Secops-matrix: multi-repo reference project

A security risk-matrix app (React + Node + Python + Postgres behind an nginx reverse proxy) built to show **one reusable Jenkins pipeline serving many repos**, with **deployment kept in its own repo** (GitOps).

Each top-level folder here is meant to be its own Git repository. They are side by side only for the demo.

## The repos

| Repo | Contents | Jenkinsfile |
|---|---|---|
| `jenkins-shared-library` | All pipeline logic (`vars/*.groovy`) | n/a (it is the library) |
| `secops-matrix-frontend` | React UI + static nginx image | `standardPipeline(name:'frontend', type:'react')` |
| `secops-matrix-node-api` | Express API, system of record for findings | `standardPipeline(name:'node-api', type:'node')` |
| `secops-matrix-python-api` | FastAPI risk-scoring engine | `standardPipeline(name:'python-api', type:'python')` |
| `secops-matrix-nginx-proxy` | Public reverse proxy config + image | `standardPipeline(name:'nginx-proxy', type:'nginx')` |
| `secops-matrix-db` | Flyway migrations (schema as code) | `standardPipeline(name:'db-migrations', type:'db')` |
| `secops-matrix-deploy` | Kustomize base + dev/staging/prod overlays, Argo CD, local compose | `promotePipeline()` |

Adding a new project means a new repo and a 2-line Jenkinsfile. Nothing else changes.

## Runtime flow (what a request does)

```
Browser
  |  https://www.secops-matrix.example.com
  v
Ingress (TLS) --> nginx-proxy :8080   (rate limit, security headers, the only public pod)
                    |-- /            --> frontend :8080    (React static files)
                    |-- /api/*       --> node-api :3000    (REST, validation)
                    |                        |-- SQL --------> postgres :5432
                    |                        '-- POST /score -> python-api :8000 (risk = likelihood x impact)
                    '-- /risk-engine/ --> python-api (internal tools only)
```
NetworkPolicies default-deny; only the proxy reaches the apps, only node-api reaches Postgres and python-api.

## Delivery flow (code to production)

```
dev pushes to app repo (e.g. node-api)
        |
        v
Jenkins multibranch picks up the repo's Jenkinsfile -> loads secops-shared-lib@v1
        |
  1 gitleaks (secrets)        fail on any secret
  2 tests (per type)          npm / pytest / nginx -t / sqlfluff
  3 Semgrep + Trivy fs        SAST + dependency CVEs, in parallel
  4 docker build
  5 Trivy image               fail on HIGH/CRITICAL
  6 (main only) push + syft SBOM + cosign sign/attest
  7 (main only) gitopsBump    clone deploy repo, `kustomize edit set image`, commit to overlays/dev
        |
        v
secops-matrix-deploy (Git is the source of truth)
        |
        v  Argo CD watches the repo
   dev  --- auto-sync ---> cluster (PreSync Job runs Flyway first, then APIs roll out)
        |
        |  run the deploy repo's Jenkins job: SERVICE=node-api FROM=dev TO=staging
        v
   promotePipeline: read tag from dev -> cosign verify -> kustomize edit in staging -> kubeconform -> commit
        |
        |  same job: FROM=staging TO=prod  (adds a manual approval by release-managers)
        v
   prod (Argo CD sync is manual-gated)
```

Key design rules:
1. **App pipelines can only write to `overlays/dev`.** Staging and prod change only through the deploy repo's pipeline, so every prod change is a reviewed, signed, audited Git commit.
2. **The same image digest moves through every environment.** Nothing is rebuilt between dev and prod.
3. **Unsigned images cannot be promoted** (`cosign verify` stage).
4. **Rollback = `git revert`** in the deploy repo.
5. **DB changes ship as a PreSync Job**, so the schema is ready before new API pods start. Write migrations backward compatible (expand, then contract).

## Walkthrough video: commit to deployment (`demo/`)

`demo/secops-matrix-dev-to-deploy.mp4` (4m18s, no audio, on-screen subtitles) shows one change travelling the whole path:
feature branch, code, a commit **blocked** by pre-commit hooks (secret + lint), the fix, a rejected commit message, push, PR checks, merge, the main build bumping the deploy repo, the rendered diff Argo CD would apply, promotion to staging, the prod approval gate, and rollback with `git revert`.

It is a recording of a real run (`demo/run_demo.sh`), not a mock-up. Regenerate it with `demo/make_video.sh`.
- **Really executed:** git, pre-commit hooks, ruff, pytest, bandit, secrets scan, `kustomize edit/build`, commits and pushes to a local deploy repo.
- **Not executed (no Docker, Jenkins server or cluster in the sandbox):** image build, Trivy, SBOM, push, cosign, Argo CD sync. `demo/ci_local.sh` mirrors the Jenkins stages and prints each skipped stage as SKIPPED.

Pre-commit hooks live in `secops-matrix-python-api/.pre-commit-config.yaml` (install once: `pip install pre-commit && pre-commit install`). Jenkins re-runs the same checks, so `--no-verify` cannot get past CI.

## Try it locally (needs Docker)

```bash
mkdir secops && cd secops
# clone every repo side by side, or copy these folders
docker compose -f secops-matrix-deploy/compose/docker-compose.yml up --build
open http://localhost:8080
curl -s localhost:8080/api/findings | jq
curl -s -X POST localhost:8080/api/findings -H 'content-type: application/json' \
  -d '{"title":"Open RDP","asset":"vm-12","likelihood":"high","impact":"high"}'
```

## One-time setup

1. Jenkins: register the library (see `jenkins-shared-library/README.md`), add the four credentials, make sure agents carry docker, gitleaks, semgrep, trivy, syft, cosign, kustomize, kubeconform.
2. Jenkins: one Multibranch job per repo (or a GitHub Organization folder, which discovers every repo with a Jenkinsfile automatically).
3. Cluster: install Argo CD and `kubectl apply -f secops-matrix-deploy/argocd/applications.yaml`.
4. Create the Secrets that are intentionally not in Git: `postgres-credentials` (username, password), `app-db-url` (url), `secops-matrix-tls`. Use External Secrets with Key Vault / Secrets Manager in real environments.
5. Put your cosign public key at `secops-matrix-deploy/cosign.pub`.

## What was and was not verified here

Verified: all YAML parses, the Python tests pass (2/2), Node syntax checks.
Not run (no Docker daemon or kustomize in this sandbox): image builds, `docker compose up`, `kustomize build`, `nginx -t`, and the Jenkins Groovy itself. Treat the first run in your Jenkins as a shakedown. Placeholders to replace: `registry.example.com`, the `acme/...` Git URLs, `secops-matrix.example.com`.

## Consultant lens

- **Why a shared library:** one place to fix a CVE-scan policy for N repos. Change once, tag `v1.1`, roll out per repo by bumping the tag.
- **Why a separate deploy repo:** different access control (developers write apps, release managers approve prod), a clean audit trail, and Argo CD gets a single source of truth.
- **Trade-off:** more repos means more onboarding overhead. Worth it past roughly 3 services or 2 teams; for a solo prototype a monorepo is faster.
- **Cost:** the stack is OSS; the real spend is agents and the cluster. Dev and staging can share a small node pool; use a managed Postgres in prod instead of the StatefulSet shown.
