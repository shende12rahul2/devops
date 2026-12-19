# Secops-matrix local lab

The full DevSecOps flow runs on one laptop: Forgejo, Jenkins, SonarQube, ZAP, DefectDojo, a registry and a "dev server"
reached over SSH. Nothing here talks to a real server or cloud account.

| Doc | What it answers |
|---|---|
| this file | what to install, how to start it, where everything is |
| [WALKTHROUGH.md](WALKTHROUGH.md) | how a build is triggered, what each stage does, which report it writes, where it lands in DefectDojo |
| [FAILURES.md](FAILURES.md) | one deliberate failure per gate: the command, the exact failure line, why, and how to fix it |

## 1. What you need

| Need | Why |
|---|---|
| Docker Engine 24+ with Compose v2 (Docker Desktop on macOS/Windows) | every service is a container |
| **10-12 GB RAM and ~4 CPUs given to Docker**, 30 GB free disk | SonarQube (Elasticsearch) + DefectDojo + Jenkins builds |
| `git`, `curl`, `bash` | `lab.sh` |
| Free ports 3000, 2222, 5000, 8065, 8080, 8081-8083, 8090, 9000 | see URLs below |
| Internet access | image pulls, Semgrep rules, OSV and Trivy databases, npm/pip/apk during builds |

Windows: run everything inside WSL2 (Ubuntu) with Docker Desktop's WSL integration on, and clone into the Linux file
system (`~/...`), not `/mnt/c`. Linux: SonarQube needs `sudo sysctl -w vm.max_map_count=262144` once per boot.

## 2. Start it

```bash
cd ~/secops/devops && git pull
cd secops-matrix/local-lab
./lab.sh up          # first run 15-30 min: builds the Jenkins and dev-server images, seeds everything
./lab.sh creds       # passwords (generated into local-lab/secrets/, which git ignores)
./lab.sh clone       # your working copies of the 7 repos, in local-lab/work/
```

`./lab.sh up` does this, in order, and is safe to run again:

1. Writes random passwords, tokens, an SSH deploy key and a cosign key pair into `secrets/`.
2. Starts Forgejo, creates `secops-admin` and a read-only `jenkins-ci` user, the `secops` org and 7 private repos
   (shared library, 5 apps, deploy). Adds a push webhook to Jenkins on every app repo, branch protection on `main`
   (PR + green pre-merge check required) and the deploy key on the deploy repo.
3. Starts SonarQube, changes the admin password, creates a CI token and a quality gate (see WALKTHROUGH.md).
4. Starts DefectDojo, creates an API token for Jenkins and the product type `Secops-matrix`.
5. Prepares the dev server (SSH user `deploy`, Docker inside, cosign public key).
6. Starts Jenkins (all jobs and credentials come from `jenkins/casc.yaml`, no clicking) and the Forgejo Actions runner.

Jenkins then indexes the 5 app repos and builds each `main` once on its own. That first round pulls many images, so
give it time. When it is done, the app is live on http://localhost:8081.

## 3. Where everything is

| What | URL | Login |
|---|---|---|
| Forgejo (code, PRs, pre-merge check) | http://localhost:3000 | `secops-admin` |
| Jenkins (CI/CD) | http://localhost:8080 | `admin` |
| SonarQube | http://localhost:9000 | `admin` |
| DefectDojo | http://localhost:8090 | `admin` |
| Registry | http://localhost:5000/v2/_catalog | none |
| App: dev / staging / prod | http://localhost:8081 / 8082 / 8083 | none |
| Release notes (Mattermost stand-in) | `./lab.sh chat` | none |

## 4. The developer flow to try first

```bash
cd work/secops-matrix-python-api
git checkout -b feat/hello
echo "# hello" >> README.md
git commit -am "docs: say hello" && git push -u origin feat/hello
```

1. **Push** -> Forgejo's webhook calls Jenkins -> Jenkins builds the branch `feat/hello` (source gates only, no deploy).
2. **Open a PR** in Forgejo -> the runner runs `.forgejo/workflows/pre-merge.yml` (pre-commit hooks + commit message check).
   `main` cannot be merged until that check is green.
3. **Merge** -> Jenkins builds `main`: all gates, then image scan, SBOM, push, cosign sign, bump the tag in the deploy
   repo, deploy to dev over SSH, health check, ZAP baseline against dev.
4. **Look at the results**: Jenkins stage view; `reports/` archived on every build; SonarQube project
   `secops-matrix-python-api`; DefectDojo product `secops-matrix-python-api`, engagement `CI main`; release note in
   `./lab.sh chat`.
5. **Promote** (manual): Jenkins job `secops-matrix-deploy` -> Build with parameters -> `ACTION=promote`, `ENV=staging`.
   Leave this for later. Stay on dev while you go through FAILURES.md.

## 5. Everyday commands

```bash
./lab.sh status              # container states
./lab.sh logs jenkins        # follow one service (forgejo, sonarqube, dd-uwsgi, dev-server, ...)
./lab.sh scenario list       # the deliberate failures (FAILURES.md)
./lab.sh down                # stop, keep all data
./lab.sh up                  # start again
./lab.sh reset               # delete everything (asks first)
```

## 6. Shortcuts that are for this lab only

These are marked `LAB-ONLY` in the files. Do not copy them to a real setup.

| Shortcut | Real setup |
|---|---|
| Jenkins runs as root, builds on the controller (6 executors) and uses a Docker-in-Docker daemon | ephemeral agents, 0 executors on the controller |
| `notifyCommit` accepts unauthenticated calls | Forgejo webhook with a secret, or the Gitea/Forgejo branch source plugin |
| Plain HTTP everywhere, insecure registry `registry:5000` | TLS everywhere |
| cosign key in a file, no transparency log | KMS key or keyless signing |
| Clones in `work/` keep the Forgejo password in `.git/config` | per-user tokens or SSH keys |
| One "dev server" container plays dev, staging and prod | separate hosts |
| `chat` is a tiny catcher that prints Mattermost webhook calls | a real Mattermost incoming webhook |

## 7. If something is stuck

| Symptom | Check |
|---|---|
| `up` waits on SonarQube forever | Docker memory too low, or `vm.max_map_count` (Linux). `./lab.sh logs sonarqube` |
| DefectDojo login rejected | the admin password is set only on the very first start; `./lab.sh reset` and `up` again |
| A push does not start a build | Jenkins -> the repo job -> "Scan Multibranch Pipeline Now". The folder scan also runs every 5 minutes |
| PR check never starts | `./lab.sh logs forgejo-runner` |
| Build fails at `docker build` / `npm ci` / `pip install` with DNS or TLS errors | the Docker daemon in the lab has no internet (corporate proxy?) - not a pipeline failure |
