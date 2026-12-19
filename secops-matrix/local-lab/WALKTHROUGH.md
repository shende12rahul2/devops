# Walkthrough: from `git push` to DefectDojo

Start the lab first ([README.md](README.md)). Code is in `jenkins-shared-library/vars/standardPipeline.groovy`; every app
repo's `Jenkinsfile` is just:

```groovy
@Library('secops-shared-lib@v1') _
standardPipeline(name: 'python-api', type: 'python')
```

## 1. How a build gets triggered

```
git push ──> Forgejo ──webhook──> http://jenkins:8080/git/notifyCommit?url=http://forgejo:3000/secops/<repo>.git
                                         │
                                         ▼
                      multibranch job <repo> re-indexes its branches
                                         │
                 a branch with a new commit ──> build of that branch (e.g. <repo> » feat%2Fhello)
```

- Every app repo is a **multibranch** job, so every branch and PR gets its own build. Only `main` deploys.
- The webhook is set by `lab.sh` (Forgejo -> repo -> Settings -> Webhooks). Forgejo only allows webhooks to the host
  `jenkins` (`FORGEJO__webhook__ALLOWED_HOST_LIST`).
- Fallback: each job also scans Forgejo every 5 minutes, so a missed webhook only delays a build.
- Manual: Jenkins -> repo job -> **Scan Multibranch Pipeline Now**, or open a branch -> **Build Now**.
- Separate from Jenkins: opening a PR triggers the **Forgejo Actions** pre-merge check
  (`.forgejo/workflows/pre-merge.yml`, status context `pre-merge / hooks (pull_request)`). Branch protection needs it
  green before merge.

## 2. The stages

The `gate(what, cmd, blocking)` helper runs each check. Blocking gates end the build with
`GATE FAILED: <what> (exit N)`. Non-blocking ones mark the build **UNSTABLE** (yellow) and continue. Every scanner
writes JSON into `reports/`, and the `post { always }` step sends every report that exists to DefectDojo, so even a
failed build is recorded.

| # | Stage | Tool (pinned) | Blocks when | Report | DefectDojo test (scan type) |
|---|---|---|---|---|---|
| 1 | Checkout | git | - | cleans old `reports/` | - |
| 2 | Pre-commit hooks | pre-commit 4.0.1 | only if `preCommit: true` (Forgejo runs them already) | - | - |
| 3 | Secrets scan | gitleaks v8.30.1 | any secret | `gitleaks.json` | Secrets - gitleaks (Gitleaks Scan) |
| 4 | Test | per type: ruff + pytest; `npm run lint` + tests; `nginx -t`; sqlfluff lint | lint error or failing test | - | - |
| 5a | SAST (Semgrep) | semgrep 1.189.0, packs per type (python: `p/ci p/python`) | any finding | `semgrep.json` | SAST - Semgrep (Semgrep JSON Report) |
| 5b | SAST (SonarQube) | sonar-scanner-cli 12, `sonar.qualitygate.wait=true` | quality gate FAILED | `sonarqube.json` | SAST - SonarQube (Generic Findings Import) |
| 5c | SCA (Trivy) | trivy 0.77.0 `fs` | fixable HIGH/CRITICAL in dependencies | `trivy-fs.json` | SCA - Trivy dependencies (Trivy Scan) |
| 5d | SCA (OSV) | osv-scanner v2.2.4 | never (report only, see FAILURES.md) | `osv.json` | SCA - OSV-Scanner (OSV Scan) |
| 5e | Licences | trivy `--scanners license` | only if `failOnLicense` | - | - |
| 5f | IaC + Dockerfile | hadolint v2.12.0, `trivy config` | hadolint error level; HIGH/CRITICAL misconfig | `hadolint.json`, `trivy-config.json` | Dockerfile - hadolint; IaC - Trivy config |
| 6 | Build image | docker build `--pull` | build error | - | - |
| 7 | Image scan | trivy `image` | fixable HIGH/CRITICAL in the image | `trivy-image.json` | Image - Trivy (Trivy Scan) |
| 8 | SBOM + push + sign | syft, docker push, cosign | (main only) | SBOM attached to the image | - |
| 9 | Bump tag + deploy to dev | git push to deploy repo, then job `secops-matrix-deploy` | (main only) deploy or health check fails | - | - |
| 10 | DAST (ZAP baseline) | zap-stable 2.16.0 against dev (`SECOPS_DAST_URL`) | only if `failOnDast` | `zap.html/.xml/.json` | DAST - ZAP baseline (ZAP Scan) |

Stages 5a-5f run in parallel and all finish, so one run shows every source problem, not just the first.

### SonarQube details
- Project key = service repo name (`secops-matrix-python-api`). Community Edition has no branch analysis, so other
  branches use `<name>--<branch>` and do not overwrite main's dashboard.
- Quality gate `secops-lab` (created by `lab.sh`, set as default) fails when the reliability or security rating is
  worse than A, i.e. on any bug or vulnerability. The "Clean as You Code" `new_*` conditions SonarQube adds to a new
  gate (such as 80% coverage on new code) are removed, because the lab does not upload coverage.
- `resources/scripts/sonar_export.py` turns open issues + hotspots into DefectDojo Generic Findings.

### ZAP details
- Runs only on `main`, after the dev deploy, against `http://dev-server:8081` (the dev app, http://localhost:8081 on your laptop) (passive baseline scan, about 1 minute).
- Exit 0 = clean, 1 = FAIL-level alerts, 2 = warnings only, 3 = ZAP error. 1/2 make the build UNSTABLE, 3 also
  UNSTABLE with a different message. Set `failOnDast: true` in a Jenkinsfile to make 1 blocking.

### Deploy details (`secops-matrix-deploy`)
- The app build bumps `<SERVICE>_TAG` in `envs/dev.env` and starts the deploy job with `ACTION=deploy ENV=dev`.
- The deploy job SSHes to the dev server as `deploy` and runs `scripts/deploy.sh dev`: `cosign verify` every image ->
  `pg_dump` -> migrations -> `docker compose up --wait` -> health check -> on failure, roll back to `good.env`.
- While any tag in an env file is still `bootstrap` (before every app has built once) the deploy job skips and says so
  in the build description.

## 3. DefectDojo layout

```
Product type   Secops-matrix
  Product      secops-matrix-python-api          <- one per repo (Jenkins job's first path part)
    Engagement CI main                            <- one per branch: CI feat/hello, CI demo/sast, ...
      Test     SAST - Semgrep                     <- one per scanner, re-used on every build
      Test     SCA - Trivy dependencies
      ...
```

- Upload uses `/api/v2/reimport-scan/` with `auto_create_context`, so products and engagements appear on first upload.
- Re-import updates the same test. Findings that disappear in a later build are **closed** (`close_old_findings`),
  so DefectDojo shows the current state, and its history shows when each finding came and went.
- Each test records branch, commit, build number and build URL.
- The upload never fails a build. Its console block looks like this (real output from the lab):

```
DefectDojo: product 'secops-matrix-nginx-proxy', engagement 'CI main'
  OK   Secrets - gitleaks           gitleaks.json      test 10, active findings: 0
  OK   SAST - Semgrep               semgrep.json       test 11, active findings: 0
  OK   SAST - SonarQube             sonarqube.json     test 12, active findings: 0
  OK   SCA - Trivy dependencies     trivy-fs.json      test 13, active findings: 0
  OK   Dockerfile - hadolint        hadolint.json      test 14, active findings: 0
  OK   IaC - Trivy config           trivy-config.json  test 15, active findings: 1
DefectDojo products: http://localhost:8090/product?name=secops-matrix-nginx-proxy
```

## 4. Where to look after a build

| Question | Place |
|---|---|
| Which gate stopped it? | console: search `GATE FAILED`; or the first red stage in the stage view |
| Full findings of a scanner | build page -> Artifacts -> `reports/` |
| Code-level detail with history | SonarQube project page |
| All findings of a repo across scanners and branches | DefectDojo product |
| What got deployed | `envs/dev.env` in the deploy repo, http://localhost:8081, `./lab.sh chat` |

## 5. Global settings Jenkins reads (set in `jenkins/casc.yaml`)

Host names are the Compose service names; on your laptop the same services are on the localhost ports in README.md.

| Variable | Lab value | Effect |
|---|---|---|
| `SECOPS_REGISTRY` | `registry:5000/secops-matrix` | where images are pushed |
| `SECOPS_DEPLOY_REPO` / `SECOPS_DEPLOY_JOB` | `ssh://git@forgejo:22/secops/secops-matrix-deploy.git` / `secops-matrix-deploy` | tag bump target and deploy job |
| `SECOPS_DAST_URL` | `http://dev-server:8081` | enables ZAP after the dev deploy |
| `SONAR_HOST_URL` | `http://sonarqube:9000` | enables the SonarQube stage (token: credential `sonar-token`) |
| `DEFECTDOJO_URL` | `http://defectdojo:8080` | enables uploads (token: credential `defectdojo-token`) |
| `SECOPS_DOCKER_NETWORK` | not set, so `host` | network for scanner containers that call those servers (`host` of the Docker-in-Docker daemon, which sits on the lab network) |
