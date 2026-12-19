# Failure cases: one per gate

Each scenario pushes a branch named `demo/<name>` that breaks exactly one gate. Jenkins builds that branch within
seconds of the push, and you watch where and why it stops. Branch builds run every source gate but never deploy,
so dev stays as it is.

```bash
./lab.sh scenario list          # the table below
./lab.sh scenario sast          # push the broken branch
./lab.sh scenario undo sast     # delete the branch again
```

How to read any failed build:

1. Jenkins -> repo job -> branch `demo/<name>` -> the build -> **Console Output** -> search for `GATE FAILED`.
   Gates in the Test stage print their own error and end with `script returned exit code N`.
2. The full report is under **Artifacts -> reports/**.
3. DefectDojo -> product `<repo>` -> engagement `CI demo/<name>` shows the same findings, because the reports are
   uploaded even when the build fails. `undo` deletes the branch but keeps that engagement as history.

| Scenario | Repo | Gate that fails | Blocking? |
|---|---|---|---|
| `secret` | python-api | Secrets scan (gitleaks) | yes |
| `test` | python-api | Test (pytest) | yes |
| `lint` | python-api | Test (ruff) | yes |
| `sast` | python-api | SAST (Semgrep) | yes |
| `sonar` | python-api | SAST (SonarQube quality gate) | yes |
| `vuln-dep` | python-api | SCA (Trivy dependencies); OSV reports | yes |
| `dockerfile` | node-api | IaC + Dockerfile (hadolint) | yes |
| `image-vuln` | python-api | Image scan (Trivy) | yes |
| `precommit` | node-api | Forgejo pre-merge check (PR cannot be merged) | yes, in Forgejo |
| `health` | python-api | dev deploy health check, then automatic rollback | yes, after merge |
| `unsigned` | deploy repo | deploy signature check (cosign verify) | yes |
| (none) | any | DAST (ZAP baseline) | no, UNSTABLE |
| (none) | any | SCA (OSV), Licences | no, report only |

---

## `secret`: a cloud key is committed

- **Change:** `app/settings.env` with an `AWS_ACCESS_KEY_ID=AKIA...` and a secret key (random, not real).
- **Stops at:** stage *Secrets scan*. Nothing after it runs: a leaked secret is not something to test or build.
- **Console:**
  ```
  Finding:     AWS_ACCESS_KEY_ID=REDACTED
  RuleID:      aws-access-token
  File:        app/settings.env
  ...
  GATE FAILED: Secrets scan (gitleaks) (exit 1). The findings are printed above and saved in reports/.
  ```
- **Why:** gitleaks scans the whole git history of the branch, not just the last commit.
- **Fix for real:** revoke the key first (it is already public in the repo), then remove the file. Deleting it in a new
  commit is not enough, because gitleaks still finds it in history. Rewrite the branch before merge, or add the
  fingerprint to `.gitleaksignore` only after the key is revoked.
- **DefectDojo:** test *Secrets - gitleaks*, 2 findings (the secret value is redacted).

## `test`: a failing unit test

- **Change:** `tests/test_demo_fail.py` expects `score("critical","critical") == 15` (it is 16).
- **Stops at:** stage *Test*. `FAILED tests/test_demo_fail.py::test_critical_times_critical_is_16`,
  then `script returned exit code 1`.
- **Why:** tests run before any security scan. A broken build is not worth scanning.
- **Fix:** fix the code or the test. Never skip tests to get a green build.

## `lint`: an unused import

- **Change:** `import os` added to the top of `app/main.py`.
- **Stops at:** stage *Test*, at `ruff check .` with `F401 'os' imported but unused`. pytest does not run.
- **Why:** lint runs locally as a pre-commit hook, in the Forgejo PR check, and again on Jenkins with the same pinned
  `ruff.toml`, so a developer who skipped the hook is still caught.
- **Fix:** `ruff check --fix .`

## `sast`: command injection and `eval`

- **Change:** `app/diagnostics.py` runs `subprocess.check_output("ping -c 1 " + host, shell=True)` and `eval(expression)`.
- **Stops at:** *SAST (Semgrep)*, with rules such as
  `python.lang.security.audit.subprocess-shell-true` and `python.lang.security.audit.eval-detected`, then
  `GATE FAILED: SAST (Semgrep) (exit 1)`.
- **Why:** Semgrep runs `p/ci` plus a pack for the language (`p/python` here). `p/ci` alone did **not** catch
  `shell=True` during testing, which is why each type has its own packs.
- **Fix:** `subprocess.run(["ping", "-c", "1", host], check=True)` and `ast.literal_eval` (or no eval at all).
  A false positive can be silenced with `# nosemgrep: <rule-id>` and a reason in the PR.
- **Note:** the SonarQube stage runs in parallel and may also flag this file. Both reports go to DefectDojo.

## `sonar`: a bug only SonarQube finds

- **Change:** `app/compare.py` returns `a == a` (both sides identical).
- **Stops at:** *SAST (SonarQube)*. Semgrep, ruff and pytest all pass on this file (checked), so it isolates the
  SonarQube gate.
  ```
  QUALITY GATE STATUS: FAILED - View details on http://sonarqube:9000/dashboard?id=secops-matrix-python-api--demo/sonar
  GATE FAILED: SonarQube quality gate (exit 3). Open http://sonarqube:9000/dashboard?id=...
  ```
- **Why:** rule python:S1764 is a Bug, so the reliability rating drops below A and gate `secops-lab` fails.
  The project key ends in `--demo/sonar` because Community Edition has no branch analysis; main's dashboard stays clean.
- **Fix:** compare `a == b`. Open the SonarQube link on your laptop as http://localhost:9000/...
- **DefectDojo:** test *SAST - SonarQube*, 1 finding.

## `vuln-dep`: a dependency with a critical CVE

- **Change:** `PyYAML==5.3` added to `requirements.txt` (CVE-2020-14343, arbitrary code execution, fixed in 5.4).
- **Stops at:** *SCA (Trivy)*: a table listing `PyYAML 5.3 CVE-2020-14343 CRITICAL fixed 5.4`, then
  `GATE FAILED: SCA (Trivy dependencies) (exit 1)`.
- **OSV:** finds the same CVE and more, but only reports them (build marked UNSTABLE if this was the only problem).
  OSV has no severity filter, and during testing it blocked on a MODERATE CVE in the test-only dependency pytest.
  Trivy is the blocking gate because it can filter on "HIGH/CRITICAL with a fix available".
- **Fix:** upgrade (`PyYAML==6.0.2`). If no fix exists yet, a time-boxed exception goes in the repo's `.trivyignore`
  (one CVE per line, with the reason and `exp:YYYY-MM-DD`). See `secops-matrix-db/.trivyignore` for a real one.

## `dockerfile`: relative WORKDIR

- **Change:** `WORKDIR app` (relative) added to node-api's Dockerfile.
- **Stops at:** *IaC + Dockerfile*: `DL3000 error: Use absolute WORKDIR`, then
  `GATE FAILED: Dockerfile lint (hadolint) (exit 1)`.
- **Why:** hadolint fails on error-level rules only (`--failure-threshold error`). Warnings and infos are still in
  `reports/hadolint.json` and in DefectDojo. `trivy config` checks the same Dockerfile for HIGH/CRITICAL
  misconfigurations (for example, running as root).
- **Fix:** `WORKDIR /app`.

## `image-vuln`: an old base image

- **Change:** python-api's `FROM` becomes `python:3.12.0-slim` (Debian 12.2, from 2023).
- **Stops at:** *Image scan*, after a successful build. A trivy scan of that base alone found
  13 CRITICAL and 95 HIGH OS-package CVEs that have fixes. Console ends with `GATE FAILED: Image scan (Trivy) (exit 1)`.
- **Why:** the source scans cannot see OS packages. Only scanning the built image does. Unfixed CVEs are ignored
  (`--ignore-unfixed`), because blocking on something nobody can fix only teaches people to turn the gate off.
- **Fix:** a current base tag, and rebuild often. The nginx, frontend, node and db Dockerfiles run `apk upgrade` for
  this reason.

## `precommit`: bad commit message and a leftover conflict marker (Forgejo, before Jenkins)

- **Change:** `NOTES.md` with `<<<<<<<` / `=======` markers, committed as `stuff`. The scenario opens a PR.
- **Stops at:** the PR's check `pre-merge / hooks (pull_request)` in Forgejo: `check-merge-conflict` fails on
  `NOTES.md`, and the commit message check rejects `stuff` (not `type: subject`). The merge button stays blocked,
  because branch protection requires that check.
- **Why:** quick checks belong before merge, on the PR, in seconds. Jenkins also builds the branch, and its gates
  pass, because they don't check commit messages.
- **Found while writing this:** `check-merge-conflict` only looks for markers while git is in the middle of a merge,
  so on a CI checkout it silently checked nothing. All repos now pass it `--assume-in-merge`.
- **Fix:** `git commit --amend -m "docs: add notes"`, remove the markers, `git push -f` to the PR branch.

## `health`: the new release is unhealthy on dev

- **Change:** `/healthz` raises an error. The scenario opens a PR. Every gate passes (the unit tests do not call
  `/healthz`), so you merge it in Forgejo.
- **What happens on main:** build, scans, push, sign, tag bump, then the deploy job runs `deploy.sh dev`:
  ```
  == roll out apps
  ... container <project>-python-api-1 is unhealthy              (Docker HEALTHCHECK, via compose --wait)
      or: !! unhealthy: http://localhost:8081/risk-engine/healthz (deploy.sh's own URL checks)
  !! deploy failed
  !! rolling back to last known-good release
  !! rollback complete: known-good release is healthy again
  ```
  The app build fails at *Bump tag + deploy to dev*. A failure message goes to `./lab.sh chat`. http://localhost:8081
  keeps serving the previous version.
- **Why:** `good.env` holds the last release that passed its health check. Migrations are never rolled back (a
  `pg_dump` is taken before each one).
- **Fix:** fix forward with a new PR that reverts the change. `./lab.sh scenario undo health` only deletes the branch.

## `unsigned`: an image that CI did not sign

- **Change:** a plain `python:3.12-alpine` is pushed as `secops-matrix/python-api:unsigned`, and `envs/dev.env` is
  pointed at it. Then the deploy job is started.
- **Stops at:** deploy job, before anything changes on dev:
  `!! signature check failed: secops-matrix/python-api:unsigned`.
- **Why:** `deploy.sh` runs `cosign verify` with the public key on the host. Only images signed by the Jenkins
  pipeline can run, so someone with registry push rights alone cannot ship code.
- **Undo:** `./lab.sh scenario undo unsigned` reverts the tag commit.

---

## Non-blocking results (build goes UNSTABLE, yellow)

| Gate | When it is yellow | Make it blocking |
|---|---|---|
| DAST (ZAP baseline) | ZAP exit 1 (FAIL alerts) or 2 (warnings). Exit 3 = ZAP itself failed. A lab check against dev gave exit 2 with 3 warnings (missing security headers) | `failOnDast: true` |
| SCA (OSV) | any OSV finding | `failOnOsv: true` (not recommended, see `vuln-dep`) |
| Licences | a HIGH/CRITICAL licence (e.g. GPL in a dependency) | `failOnLicense: true` |
| IaC misconfiguration (Trivy config) | with `failOnVuln: false` only | default is blocking |
| SonarQube | with `failOnSonar: false` only | default is blocking |

## Exit codes you will see

| Tool | 0 | 1 | Other |
|---|---|---|---|
| gitleaks, semgrep `--error`, trivy `--exit-code 1`, hadolint | clean | findings | 2+ = tool error (bad flag, no network) |
| sonar-scanner with `qualitygate.wait` | gate passed | analysis error | 3 = quality gate failed |
| osv-scanner | clean | findings | 127 = scanner error; 128 = nothing to scan (treated as clean) |
| ZAP baseline | clean | FAIL alerts | 2 = warnings, 3 = ZAP error |
| `docker build` | ok | step failed | the failing `RUN` prints its own code, e.g. 99 from `apk` with no network |

## When the failure is the lab, not the code

| Message | Meaning |
|---|---|
| `DNS: name does not exist`, `exit code 99` at `apk upgrade` in *Build image* | the Docker-in-Docker daemon has no internet |
| `npm error Exit handler never called!` / `Cannot find module` in *Test* | npm could not download packages |
| `SSL: CERTIFICATE_VERIFY_FAILED` from pip | a TLS-inspecting proxy; add its CA to the build, never turn verification off |
| DefectDojo upload `FAIL ... 403` | the CI user is not in the product type's authorized users; run `./lab.sh up` again |
| SonarQube stage hangs at "waiting for quality gate" | SonarQube is still starting or out of memory |

All of these appeared while building the lab in a sandbox with no internet for containers. On a laptop with normal
internet they should not.
