# secops-shared-lib (Jenkins Shared Library)

One library, every project. App repos hold a 3-line Jenkinsfile; all logic lives here and is versioned by Git tag.

## Register once (Manage Jenkins -> System -> Global Pipeline Libraries)
- Name: `secops-shared-lib`  Default version: `v1`  Retrieval: Modern SCM -> this repo
- Allow default version to be overridden: yes (so a team can test `@Library('secops-shared-lib@feature-x')`)

## Use in any repo
```groovy
@Library('secops-shared-lib@v1') _
standardPipeline(name: 'node-api', type: 'node')
```
Options: `registry`, `deployRepo`, `deployJob`, `autoDeployEnv`, `testCmd`, `trivySeverity`, `failOnVuln`, `agentLabel` (more below).

## Steps provided (vars/)
| Step | Purpose |
|---|---|
| `standardPipeline` | gitleaks -> tests -> Semgrep + Trivy fs -> build -> Trivy image -> push/SBOM/cosign -> `bumpTag` + trigger dev deploy |
| `langTest` | per-type default test command (node, react, python, nginx, db) |
| `publishImage` | docker push + syft SBOM + cosign sign/attest |
| `bumpTag` | sets `<SERVICE>_TAG` in `envs/dev.env` of the deploy repo and pushes |
| `deployCompose` | SSH deploy of an environment (`scripts/remote-deploy.sh`), or rollback |
| `deployPipeline` | Jenkinsfile of the deploy repo: deploy / promote / rollback, prod behind approval |

## Required Jenkins credentials
`registry-creds` (user/pass), `cosign-key` (file), `cosign-password` (secret text), `deploy-repo-ssh` (git key with push access to the deploy repo), `deploy-ssh` (SSH key of the `deploy` user on the target hosts).

Job name expected by default: `secops-matrix-deploy/main` (override with `deployJob:`).

## Agent image must contain
docker (with compose v2), git, ssh, gitleaks, semgrep, trivy, syft, cosign.

## Jenkins plugins required
`workflow-aggregator` (Pipeline), `git`, `ssh-agent`, `credentials-binding`, `timestamper` (the pipeline uses `timestamps()`), and a multibranch job per repo
(`when { branch 'main' }` only works in multibranch jobs). Found by running this on a real Jenkins: without `timestamper` the pipeline fails to compile.

## Mattermost release notes
`notifyMattermost` posts to an incoming webhook (Jenkins secret-text credential `mattermost-webhook`, URL of the form `https://chat.example.com/hooks/<id>`).
`releaseNotes()` groups the conventional-commit subjects since the last successful build into Features / Fixes / Other.
Messages: CI success on main (release note), CI failure on main, deploy success (tags now running) and deploy failure.
A missing credential or a chat outage is logged and ignored; it never fails a build.

## Image scan policy
Trivy runs with `--ignore-unfixed`: the gate blocks on HIGH/CRITICAL findings that have a fix available. Unfixed OS CVEs are not release blockers.
Fixable OS-package findings mean the base image is stale: rebuild on a fresh base (or `apt-get upgrade` in the Dockerfile).

## Versioning rules
Never edit `v1` in place. Fix forward: tag `v1.1`, move `v1` after smoke-testing on one repo via `@Library('secops-shared-lib@v1.1-rc')`.

## Adding a new language
Add one `case` in `vars/langTest.groovy` plus a Dockerfile in the app repo. No change to any other repo.

## Forgejo gate and DevSecOps stages

**Split of work.** Forgejo Actions runs only the fast pre-merge gate (`templates/forgejo/pre-merge.yml`: the repo's
pre-commit hooks plus the commit-message check). Jenkins runs everything heavy. If Forgejo Actions or a runner is not
available, set `preCommit: true` and Jenkins runs the hooks itself, so Jenkins alone covers every check.

Stage order on Jenkins: pre-commit (optional) -> secrets (gitleaks) -> tests -> parallel source security
(SAST Semgrep, SCA Trivy, SCA OSV-Scanner, licences, Dockerfile/IaC with hadolint + trivy config) -> build ->
image scan -> (main) SBOM, push, cosign -> bump tag + deploy dev -> (main, if `dastUrl` set) DAST with ZAP baseline.

Options: `preCommit`, `licenseScan`, `failOnLicense`, `iacScan`, `osvScan`, `failOnOsv` (default false), `dastUrl`,
`failOnDast`, `sonar`, `failOnSonar`, `sonarProjectKey`, `defectDojo`, `ddProductType`, `ddProduct`, `dockerNetwork`,
plus pinned image overrides `hadolintImage`, `osvImage`, `sonarImage`, `pythonImage`, `zapImage`.

Installation-wide defaults come from Jenkins global environment variables, so Jenkinsfiles stay 3 lines:

| Variable | Default for | Effect when set |
|---|---|---|
| `SECOPS_REGISTRY`, `SECOPS_DEPLOY_REPO`, `SECOPS_DEPLOY_JOB` | `registry`, `deployRepo`, `deployJob` | |
| `SECOPS_DAST_URL` | `dastUrl` | ZAP baseline runs after the dev deploy |
| `SONAR_HOST_URL` | `sonar` | SonarQube analysis + quality gate (credential `sonar-token`) |
| `DEFECTDOJO_URL` | `defectDojo` | every report is uploaded (credential `defectdojo-token`) |
| `SECOPS_DOCKER_NETWORK` | `dockerNetwork` (default `host`) | network of scanner containers that call those servers |

**Reports and DefectDojo.** Every scanner writes JSON to `reports/` (archived on every build). `post { always }` runs
`defectDojoUpload`, which re-imports each report (`resources/scripts/defectdojo_upload.py`, standard library only):
one product per repo, one engagement per branch (`CI <branch>`), one test per scanner, old findings closed
automatically. A DefectDojo outage never fails a build. SonarQube issues and hotspots are exported with
`resources/scripts/sonar_export.py` as Generic Findings.

**SCA policy.** Trivy is the blocking dependency gate (fixable HIGH/CRITICAL). OSV-Scanner reports only, because it has no
severity filter.

Status: every stage up to and including *Build image* has run end to end in the local lab (`../local-lab`), with
SonarQube and DefectDojo. Push, sign, deploy and ZAP from Jenkins have not yet been run there. The scenarios in
`../local-lab/FAILURES.md` exercise each gate.

## Hardening applied (security review)

| Was | Now | Why |
|---|---|---|
| `failOnVuln: false` silently passed everything | `blockCritical: true` (default): a CRITICAL finding with a fix fails even in report-only mode | report-only must be a time-boxed exception, not a way to ship known-critical bugs |
| exceptions had no home | accepted risks go in the repo's `.trivyignore`, one CVE per line with reason and expiry date | exceptions are reviewed in PRs and expire |
| `semgrep --config auto` | `semgrepConfig: 'p/ci'` with `--metrics=off` | `auto` is non-deterministic and uploads metrics |
| ZAP `:stable`, unpinned `pre-commit` | pinned image and version | the same commit must give the same pipeline result |
| images deployed unchecked | `deploy.sh` runs `cosign verify` when `cosign.pub` is on the host | only images our CI built and signed can run |
| migrations without backup | `deploy.sh` takes `pg_dump` before every migration | migrations are never rolled back |
| dependencies updated by hand | `renovate.json` in every repo (needs a Renovate bot on Forgejo) | known-vulnerable versions get a PR automatically |

Forgejo actions are now pinned by commit SHA.

Still recommended, not done here: run Jenkins agents as ephemeral containers without the host Docker socket; keep the
cosign key in a KMS or use keyless signing; require signed commits on `main`;
ship backups off the host; add runtime monitoring and alerts.
