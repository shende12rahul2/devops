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
Options: `registry`, `deployRepo`, `devOverlay`, `testCmd`, `trivySeverity`, `failOnVuln`, `agentLabel`.

## Steps provided (vars/)
| Step | Purpose |
|---|---|
| `standardPipeline` | gitleaks -> tests -> Semgrep + Trivy fs -> build -> Trivy image -> push/SBOM/cosign -> bump dev in deploy repo |
| `langTest` | per-type default test command (node, react, python, nginx, db) |
| `publishImage` | docker push + syft SBOM + cosign sign/attest |
| `gitopsBump` | `kustomize edit set image` in the deployment repo, dev overlay only |
| `promotePipeline` | used by the deploy repo: dev -> staging -> prod with signature verify + approval |

## Required Jenkins credentials
`registry-creds` (user/pass), `cosign-key` (file), `cosign-password` (secret text), `deploy-repo-ssh` (SSH key with push access to the deploy repo).

## Agent image must contain
docker, git, gitleaks, semgrep, trivy, syft, cosign, kustomize, kubeconform.

## Versioning rules
Never edit `v1` in place. Fix forward: tag `v1.1`, move `v1` after smoke-testing on one repo via `@Library('secops-shared-lib@v1.1-rc')`.

## Adding a new language
Add one `case` in `vars/langTest.groovy` plus a Dockerfile in the app repo. No change to any other repo.
