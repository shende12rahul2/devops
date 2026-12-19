#!/usr/bin/env bash
# Secops-matrix local lab - the whole DevSecOps flow on one laptop.
#   ./lab.sh up                  start everything, create secrets, seed Forgejo/SonarQube/DefectDojo (first run ~15-30 min)
#   ./lab.sh urls | creds        where everything is and how to log in
#   ./lab.sh clone               clone all repos into ./work (your "laptop" copies)
#   ./lab.sh scenario list       deliberate failures, one per gate (see FAILURES.md)
#   ./lab.sh scenario <name>     push a branch that breaks that gate and watch Jenkins stop it
#   ./lab.sh chat                follow the Mattermost stand-in (release notes)
#   ./lab.sh status | logs <svc> | down | reset
set -euo pipefail

LAB=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
SRC=$(cd "$LAB/.." && pwd)            # the secops-matrix folder with the component repos
S="$LAB/secrets"                      # generated, git-ignored
W="$LAB/work"                         # your working clones, git-ignored
cd "$LAB"

FJ=http://localhost:3000 JK=http://localhost:8080 SQ=http://localhost:9000 DD=http://localhost:8090
ORG=secops
APPS="secops-matrix-python-api secops-matrix-node-api secops-matrix-frontend secops-matrix-nginx-proxy secops-matrix-db"
REPOS="jenkins-shared-library $APPS secops-matrix-deploy"
COSIGN_IMAGE=gcr.io/projectsigstore/cosign:v2.4.1
PRE_MERGE_CONTEXT="pre-merge / hooks (pull_request)"

dc()   { docker compose "$@"; }
log()  { printf '\n\033[1;36m==> %s\033[0m\n' "$*"; }
ok()   { printf '    \033[32mok\033[0m %s\n' "$*"; }
warn() { printf '    \033[33m!! %s\033[0m\n' "$*"; }
die()  { printf '\033[1;31mERROR: %s\033[0m\n' "$*" >&2; exit 1; }
rand() { (set +o pipefail; LC_ALL=C tr -dc "${2:-A-Za-z0-9}" </dev/urandom | head -c "${1:-24}"); }
sec()  { cat "$S/$1"; }
put()  { [ -s "$S/$1" ] || { printf '%s' "$2" > "$S/$1"; chmod 600 "$S/$1"; }; }
json_field() { { grep -o "\"$1\": *\"[^\"]*\"" || true; } | head -1 | sed 's/.*: *"\(.*\)"/\1/'; }
json_num()   { { grep -o "\"$1\": *[0-9]*" || true; } | head -1 | sed 's/.*: *//'; }

wait_for() {  # wait_for <name> <seconds> <command...>
  local name=$1 max=$2 t=0; shift 2
  printf '    waiting for %s ' "$name"
  until "$@" >/dev/null 2>&1; do
    t=$((t + 5)); [ $t -ge "$max" ] && { echo; die "$name not ready after ${max}s (try: ./lab.sh logs <service>)"; }
    printf '.'; sleep 5
  done
  echo " ready"
}

# ------------------------------------------------------------------ preflight + secrets
preflight() {
  log "Checking your laptop"
  command -v docker >/dev/null || die "Docker is not installed (Docker Desktop, OrbStack, Colima or Docker Engine)"
  docker info >/dev/null 2>&1 || die "Docker is installed but not running"
  docker compose version >/dev/null 2>&1 || die "Docker Compose v2 is missing ('docker compose', not 'docker-compose')"
  command -v git >/dev/null || die "git is missing"
  command -v curl >/dev/null || die "curl is missing"
  local mem; mem=$(docker info --format '{{.MemTotal}}' 2>/dev/null || echo 0)
  if [ "$mem" -lt 10000000000 ]; then
    warn "Docker has $((mem / 1024 / 1024 / 1024)) GB of memory. Give it at least 10 GB (12+ recommended) in Docker's settings."
  fi
  ok "docker $(docker version --format '{{.Server.Version}}'), $(docker compose version --short), git, curl"
}

keypair() {  # keypair <name> : ed25519 SSH key pair in secrets/
  [ -s "$S/$1" ] && return
  if command -v ssh-keygen >/dev/null; then
    ssh-keygen -q -t ed25519 -N '' -C "secops-lab-$1" -f "$S/$1"
  else
    docker run --rm -v "$S":/k alpine:3.20 sh -c "apk add -q openssh-keygen && ssh-keygen -q -t ed25519 -N '' -C secops-lab-$1 -f /k/$1 && chown $(id -u):$(id -g) /k/$1 /k/$1.pub"
  fi
  chmod 600 "$S/$1"
}

gen_secrets() {
  log "Creating lab secrets in local-lab/secrets/ (git-ignored, only on this laptop)"
  mkdir -p "$S"; chmod 700 "$S"
  put jenkins_admin_pass "$(rand 20)"
  put forgejo_admin_pass "$(rand 20)"
  put forgejo_ci_pass    "$(rand 20)"
  put sonar_admin_pass   "$(rand 16)Aa1!"
  put sonar_ci_pass      "$(rand 16)Aa1!"
  put dd_admin_pass      "$(rand 16)Aa1!"
  put dd_ci_pass         "$(rand 16)Aa1!"
  put runner_secret      "$(rand 40 a-f0-9)"
  put cosign_pass        "$(rand 24)"
  for e in dev staging prod; do put "pg_$e" "$(rand 24)"; done
  keypair deploy_key        # Jenkins -> dev-server (deploy user)
  keypair deploy_repo_key   # Jenkins -> Forgejo deploy repo (bumpTag / promote push)
  if [ ! -s "$S/cosign.key" ]; then
    docker run --rm --user "$(id -u):$(id -g)" -e COSIGN_PASSWORD="$(sec cosign_pass)" -v "$S":/k -w /k "$COSIGN_IMAGE" generate-key-pair >/dev/null 2>&1
  fi
  chmod 644 "$S/dd_admin_pass"   # DefectDojo runs as uid 1001 and reads it through a bind mount
  base64 < "$S/cosign.key" | tr -d '\n' > "$S/cosign_key_b64"; chmod 600 "$S/cosign_key_b64" "$S/cosign.key"
  for f in forgejo_ci_token sonar_token dd_token; do [ -f "$S/$f" ] || : > "$S/$f"; done
  ok "passwords, SSH keys and the cosign signing key"
}

# ------------------------------------------------------------------ Forgejo
fj()      { curl -fsS -u "secops-admin:$(sec forgejo_admin_pass)" -H 'Content-Type: application/json' "$@"; }
fj_code() { curl -sS -o /dev/null -w '%{http_code}' -u "secops-admin:$(sec forgejo_admin_pass)" -H 'Content-Type: application/json' "$@"; }
fj_cli()  { dc exec -T -u git forgejo forgejo "$@"; }

lab_overrides() {  # run inside a fresh copy of the deploy repo
  local e port
  for e in dev staging prod; do
    case $e in dev) port=8081 ;; staging) port=8082 ;; prod) port=8083 ;; esac
    sed -e "s#^REGISTRY=.*#REGISTRY=registry:5000/secops-matrix#" \
        -e "s#^DEPLOY_HOST=.*#DEPLOY_HOST=deploy@dev-server#" \
        -e "s#^DEPLOY_DIR=.*#DEPLOY_DIR=/opt/secops-matrix/$e#" \
        -e "s#^PUBLIC_PORT=.*#PUBLIC_PORT=$port#" "envs/$e.env" > "envs/$e.env.tmp" && mv "envs/$e.env.tmp" "envs/$e.env"
  done
  git add -A && git -c user.name="Lab Seed" -c user.email=seed@lab.local commit -qm "chore(lab): point dev, staging and prod at the local lab server"
}

push_repo() {  # push_repo <repo> : import the folder from this monorepo as its own Forgejo repo
  local r=$1 tmp; tmp=$(mktemp -d)
  tar -C "$SRC/$r" --exclude=node_modules --exclude=.pytest_cache --exclude=.ruff_cache --exclude=__pycache__ \
      --exclude=.deploy --exclude=reports --exclude=build --exclude=.scannerwork -cf - . | tar -C "$tmp" -xf -
  (
    cd "$tmp"
    git init -q -b main
    git add -A
    git -c user.name="Lab Seed" -c user.email=seed@lab.local commit -qm "chore: import $r"
    [ "$r" = secops-matrix-deploy ] && lab_overrides
    git push -q "http://secops-admin:$(sec forgejo_admin_pass)@localhost:3000/$ORG/$r.git" main
    if [ "$r" = jenkins-shared-library ]; then git tag v1 && git push -q "http://secops-admin:$(sec forgejo_admin_pass)@localhost:3000/$ORG/$r.git" v1; fi
  )
  rm -rf "$tmp"
}

seed_forgejo() {
  log "Forgejo: users, organisation, repositories, webhooks, deploy key, branch protection"
  fj_cli admin user create --admin --username secops-admin --password "$(sec forgejo_admin_pass)" \
     --email admin@lab.local --must-change-password=false >/dev/null 2>&1 && ok "user secops-admin (you)" || ok "user secops-admin exists"
  fj_cli admin user create --username jenkins-ci --password "$(sec forgejo_ci_pass)" \
     --email jenkins@lab.local --must-change-password=false >/dev/null 2>&1 && ok "user jenkins-ci (read-only CI user)" || ok "user jenkins-ci exists"
  if [ ! -s "$S/forgejo_ci_token" ]; then
    curl -fsS -u "jenkins-ci:$(sec forgejo_ci_pass)" -H 'Content-Type: application/json' \
      -d "{\"name\":\"jenkins-$(rand 6)\",\"scopes\":[\"read:repository\"]}" "$FJ/api/v1/users/jenkins-ci/tokens" \
      | json_field sha1 | tr -d '\n' > "$S/forgejo_ci_token"
    [ -s "$S/forgejo_ci_token" ] || die "could not create the jenkins-ci token"
    ok "jenkins-ci token (scope read:repository)"
  fi
  [ "$(fj_code "$FJ/api/v1/orgs/$ORG")" = 200 ] || fj -d "{\"username\":\"$ORG\",\"full_name\":\"Secops-matrix\"}" "$FJ/api/v1/orgs" >/dev/null
  ok "organisation $ORG"

  local r code
  for r in $REPOS; do
    code=$(fj_code -d "{\"name\":\"$r\",\"private\":true,\"default_branch\":\"main\"}" "$FJ/api/v1/orgs/$ORG/repos")
    if [ "$code" = 201 ]; then push_repo "$r"; ok "repo $ORG/$r (private, imported)"; else ok "repo $ORG/$r exists"; fi
    fj -X PUT -d '{"permission":"read"}' "$FJ/api/v1/repos/$ORG/$r/collaborators/jenkins-ci" >/dev/null
  done

  for r in $APPS; do
    if ! fj "$FJ/api/v1/repos/$ORG/$r/hooks" | grep -q notifyCommit; then
      fj -d "{\"type\":\"forgejo\",\"active\":true,\"events\":[\"push\"],\"config\":{\"content_type\":\"json\",\"url\":\"http://jenkins:8080/git/notifyCommit?url=http://forgejo:3000/$ORG/$r.git\"}}" \
        "$FJ/api/v1/repos/$ORG/$r/hooks" >/dev/null
    fi
    if [ "$(fj_code "$FJ/api/v1/repos/$ORG/$r/branch_protections/main")" != 200 ]; then
      fj -d "{\"rule_name\":\"main\",\"enable_push\":false,\"enable_status_check\":true,\"status_check_contexts\":[\"$PRE_MERGE_CONTEXT\"],\"required_approvals\":0}" \
        "$FJ/api/v1/repos/$ORG/$r/branch_protections" >/dev/null
    fi
  done
  ok "push webhooks -> Jenkins, and main protected (no direct push, pre-merge check must pass) on the 5 app repos"

  if ! fj "$FJ/api/v1/repos/$ORG/secops-matrix-deploy/keys" | grep -q 'jenkins'; then
    fj -d "{\"title\":\"jenkins (bumpTag, promote)\",\"key\":\"$(cat "$S/deploy_repo_key.pub")\",\"read_only\":false}" \
      "$FJ/api/v1/repos/$ORG/secops-matrix-deploy/keys" >/dev/null
  fi
  ok "deploy key with write access on secops-matrix-deploy (only Jenkins can change release tags)"

  fj_cli forgejo-cli actions register --name lab-runner --secret "$(sec runner_secret)" >/dev/null
  ok "Actions runner registered (pre-merge checks)"
}

# ------------------------------------------------------------------ SonarQube
sq()      { curl -fsS -u "admin:$(sec sonar_admin_pass)" "$@"; }
sq_post() { curl -sS -o /dev/null -w '%{http_code}' -u "admin:$(sec sonar_admin_pass)" -X POST "$@"; }

setup_sonar() {
  log "SonarQube: admin password, jenkins-ci user + token, quality gate"
  if curl -fsS -u admin:admin "$SQ/api/authentication/validate" | grep -q '"valid":true'; then
    curl -fsS -u admin:admin -X POST "$SQ/api/users/change_password" --data-urlencode login=admin \
      --data-urlencode previousPassword=admin --data-urlencode "password=$(sec sonar_admin_pass)" >/dev/null
  fi
  sq "$SQ/api/authentication/validate" | grep -q '"valid":true' || die "SonarQube admin login failed (./lab.sh reset starts over)"
  ok "admin password changed from the default"
  sq_post "$SQ/api/users/create" --data-urlencode login=jenkins-ci --data-urlencode "name=Jenkins CI" \
    --data-urlencode "password=$(sec sonar_ci_pass)" >/dev/null
  for p in scan provisioning; do sq_post "$SQ/api/permissions/add_user" -d login=jenkins-ci -d "permission=$p" >/dev/null; done
  if [ ! -s "$S/sonar_token" ]; then
    sq -X POST "$SQ/api/user_tokens/generate" -d login=jenkins-ci -d "name=jenkins-$(rand 6)" | json_field token | tr -d '\n' > "$S/sonar_token"
    [ -s "$S/sonar_token" ] || die "could not create the SonarQube token"
  fi
  ok "user jenkins-ci (Execute Analysis + Create Projects only) and its token"
  sq_post "$SQ/api/qualitygates/create" -d name=secops-lab >/dev/null
  local m
  for m in reliability security; do
    [ "$(sq_post "$SQ/api/qualitygates/create_condition" -d gateName=secops-lab -d "metric=software_quality_${m}_rating" -d op=GT -d error=1)" = 200 ] \
      || sq_post "$SQ/api/qualitygates/create_condition" -d gateName=secops-lab -d "metric=${m}_rating" -d op=GT -d error=1 >/dev/null
  done
  # New gates come with "Clean as You Code" conditions (new_coverage >= 80%, ...). The lab has no coverage reports,
  # so those would fail every second build on main. Keep only the two rating conditions above.
  sq "$SQ/api/qualitygates/show?name=secops-lab" | grep -o '"id":"[^"]*","metric":"new_[a-z_]*"' | cut -d'"' -f4 \
    | while read -r cid; do sq_post "$SQ/api/qualitygates/delete_condition" -d "id=$cid" >/dev/null; done
  sq_post "$SQ/api/qualitygates/set_as_default" -d name=secops-lab >/dev/null
  ok "quality gate 'secops-lab' is the default: fails on any bug or vulnerability (reliability/security rating worse than A)"
}

# ------------------------------------------------------------------ DefectDojo
dd_token_for() { curl -fsS -H 'Content-Type: application/json' -d "{\"username\":\"$1\",\"password\":\"$2\"}" "$DD/api/v2/api-token-auth/" | json_field token; }

setup_dojo() {
  log "DefectDojo: product type, jenkins-ci user + API token"
  local at uid pt
  at=$(dd_token_for admin "$(sec dd_admin_pass)"); [ -n "$at" ] || die "DefectDojo admin login failed"
  ddapi() { curl -sS -H "Authorization: Token $at" -H 'Content-Type: application/json' "$@"; }
  pt=$(ddapi "$DD/api/v2/product_types/?name=Secops-matrix" | json_num id)
  [ -n "$pt" ] || pt=$(ddapi -d '{"name":"Secops-matrix","description":"One product per repository, one engagement per branch"}' "$DD/api/v2/product_types/" | json_num id)
  [ -n "$pt" ] || die "could not create the DefectDojo product type"
  ok "product type Secops-matrix"
  uid=$(ddapi "$DD/api/v2/users/?username=jenkins-ci" | json_num id)
  if [ -z "$uid" ]; then
    uid=$(ddapi -d "{\"username\":\"jenkins-ci\",\"first_name\":\"Jenkins\",\"last_name\":\"CI\",\"email\":\"jenkins@lab.local\",\"is_active\":true,\"password\":\"$(sec dd_ci_pass)\"}" \
      "$DD/api/v2/users/" | json_num id)
  fi
  [ -n "$uid" ] || die "could not create the DefectDojo jenkins-ci user"
  # Open-source DefectDojo 3.x authorises through "authorized users" of a product type (the Reader/Writer/...
  # roles moved to the commercial edition). jenkins-ci gets exactly one product type - not staff, not superuser.
  ddapi -o /dev/null -X PATCH -d "{\"authorized_users\":[$uid]}" "$DD/api/v2/product_types/$pt/"
  if [ ! -s "$S/dd_token" ]; then
    dd_token_for jenkins-ci "$(sec dd_ci_pass)" | tr -d '\n' > "$S/dd_token"
    [ -s "$S/dd_token" ] || die "could not get the DefectDojo token for jenkins-ci"
  fi
  ok "user jenkins-ci (authorised on product type Secops-matrix only: creates one product per repo, imports scans) and its API token"
}

# ------------------------------------------------------------------ dev-server
prep_server() {
  log "dev-server: deploy folders, secrets.env and cosign.pub for dev, staging, prod"
  local e
  for e in dev staging prod; do
    dc exec -T dev-server sh -c "mkdir -p /opt/secops-matrix/$e/backups && chown -R deploy:deploy /opt/secops-matrix"
    printf 'POSTGRES_USER=secops\nPOSTGRES_PASSWORD=%s\n' "$(sec "pg_$e")" \
      | dc exec -T -u deploy dev-server sh -c "umask 077; cat > /opt/secops-matrix/$e/secrets.env"
    dc exec -T -u deploy dev-server sh -c "cat > /opt/secops-matrix/$e/cosign.pub" < "$S/cosign.pub"
  done
  ok "unsigned images will be refused (cosign.pub present in every environment)"
}

sonar_ready() { curl -fsS "$SQ/api/system/status" | grep -q '"UP"'; }
dojo_ready()  { [ -n "$(dd_token_for admin "$(sec dd_admin_pass)" 2>/dev/null)" ]; }

# ------------------------------------------------------------------ commands
cmd_up() {
  preflight
  gen_secrets
  log "Building the lab images (Jenkins, dev-server) and starting the core services"
  dc --profile full build
  dc up -d
  wait_for Forgejo 300 curl -fsS "$FJ/api/healthz"
  seed_forgejo
  wait_for SonarQube 600 sonar_ready
  setup_sonar
  wait_for DefectDojo 900 dojo_ready
  setup_dojo
  wait_for dev-server 120 dc exec -T dev-server docker info
  prep_server
  log "Starting Jenkins and the Forgejo Actions runner"
  dc --profile full up -d
  wait_for Jenkins 600 curl -fsS -o /dev/null "$JK/login"
  cmd_urls
  cat <<EOF

  Jenkins is now indexing the five app repos. Indexing builds each main branch once, so the first
  full run (5 builds + deploys to dev) starts by itself. It takes a while the first time (image pulls).
  Watch it at $JK  (login: ./lab.sh creds). Then follow WALKTHROUGH.md.
EOF
}

cmd_urls() {
  cat <<EOF

  Forgejo (git + pull requests) ... $FJ          user secops-admin
  Jenkins (CI/CD) ................. $JK          user admin
  SonarQube ....................... $SQ          user admin
  DefectDojo ...................... $DD          user admin
  Registry ........................ http://localhost:5000/v2/_catalog
  App on dev / staging / prod ..... http://localhost:8081  :8082  :8083
  Release notes (chat stand-in) ... ./lab.sh chat
  Passwords ....................... ./lab.sh creds
EOF
}

cmd_creds() {
  [ -d "$S" ] || die "no secrets yet - run ./lab.sh up"
  cat <<EOF
  Forgejo     secops-admin / $(sec forgejo_admin_pass)
  Jenkins     admin        / $(sec jenkins_admin_pass)
  SonarQube   admin        / $(sec sonar_admin_pass)
  DefectDojo  admin        / $(sec dd_admin_pass)
  (CI users and tokens are in local-lab/secrets/ - never commit that folder)
EOF
}

cmd_clone() {
  mkdir -p "$W"
  local r
  for r in $REPOS; do
    if [ -d "$W/$r/.git" ]; then (cd "$W/$r" && git pull -q --ff-only) && ok "updated work/$r"
    else
      git clone -q "http://secops-admin:$(sec forgejo_admin_pass)@localhost:3000/$ORG/$r.git" "$W/$r"
      git -C "$W/$r" config user.name "Lab Developer"; git -C "$W/$r" config user.email dev@lab.local
      ok "cloned work/$r"
    fi
  done
  echo "    LAB-ONLY: the clones keep the Forgejo password in .git/config so scenarios can push without prompting."
}

# ------------------------------------------------------------------ failure scenarios (see FAILURES.md)
SCENARIOS="secret test lint sast sonar vuln-dep dockerfile image-vuln precommit health unsigned"

scenario_branch() {  # scenario_branch <repo> <name>: fresh branch from main in work/<repo>
  [ -d "$W/$1/.git" ] || cmd_clone >/dev/null
  cd "$W/$1"; git fetch -q origin; git checkout -q -B "demo/$2" origin/main
}
scenario_push() {    # scenario_push <commit message> [open-pr]
  git add -A; git commit -qm "$1"; git push -q -f origin HEAD
  local repo b; repo=$(basename "$PWD"); b=$(git rev-parse --abbrev-ref HEAD)
  echo "    pushed branch $b to $ORG/$repo -> Jenkins builds it within a few seconds: $JK/job/$repo/"
  if [ "${2:-}" = open-pr ]; then
    fj -d "{\"title\":\"$1\",\"head\":\"$b\",\"base\":\"main\",\"body\":\"Lab scenario. Watch the pre-merge check, then merge it in the UI.\"}" \
      "$FJ/api/v1/repos/$ORG/$repo/pulls" | json_num number | sed "s#^#    opened pull request $FJ/$ORG/$repo/pulls/#"
  fi
  cd "$LAB"
}

jenkins_post() {  # jenkins_post <path> : POST with a CSRF crumb, as admin
  local jar; jar=$(mktemp)
  local crumb; crumb=$(curl -fsS -c "$jar" -u "admin:$(sec jenkins_admin_pass)" "$JK/crumbIssuer/api/json" | json_field crumb)
  curl -fsS -b "$jar" -u "admin:$(sec jenkins_admin_pass)" -H "Jenkins-Crumb: $crumb" -X POST "$JK$1" >/dev/null
  rm -f "$jar"
}

cmd_scenario() {
  local name=${1:-list}
  case $name in
    list)
      cat <<EOF
  secret      python-api  a cloud key committed             -> Secrets scan (gitleaks) FAILS, nothing else runs
  test        python-api  a failing unit test               -> Test FAILS
  lint        python-api  an unused import                  -> Test FAILS at "ruff check"
  sast        python-api  shell=True with user input, eval  -> SAST (Semgrep) FAILS
  sonar       python-api  a bug SonarQube detects           -> SAST (SonarQube) quality gate FAILS
  vuln-dep    python-api  PyYAML 5.3 (critical CVE)          -> SCA (Trivy) FAILS (OSV reports it)
  dockerfile  node-api    relative WORKDIR                  -> IaC + Dockerfile (hadolint) FAILS
  image-vuln  python-api  a 2023 base image                 -> Image scan (Trivy) FAILS after the build
  precommit   node-api    bad commit message + conflict mark -> Forgejo pre-merge check FAILS, PR cannot merge
  health      python-api  /healthz returns 500 (opens a PR)  -> after merge: dev deploy health check FAILS, auto-rollback
  unsigned    deploy repo an unsigned image tag on dev        -> deploy refuses it (cosign verify), nothing changes
  undo <name>             delete the scenario branch (and for 'unsigned', revert the tag)
EOF
      ;;
    secret)
      scenario_branch secops-matrix-python-api secret
      printf 'AWS_ACCESS_KEY_ID=AKIA%s\nAWS_SECRET_ACCESS_KEY=%s\n' "$(rand 16 A-Z2-7)" "$(rand 40)" > app/settings.env
      scenario_push "feat: add cloud settings" ;;
    test)
      scenario_branch secops-matrix-python-api test
      printf 'from app.main import score\n\n\ndef test_critical_times_critical_is_16():\n    assert score("critical", "critical") == 15\n' > tests/test_demo_fail.py
      scenario_push "test: expect the wrong maximum score" ;;
    lint)
      scenario_branch secops-matrix-python-api lint
      { echo "import os"; cat app/main.py; } > app/main.py.new && mv app/main.py.new app/main.py
      scenario_push "chore: import os for later" ;;
    sast)
      scenario_branch secops-matrix-python-api sast
      cat > app/diagnostics.py <<'PY'
"""DELIBERATELY UNSAFE (lab scenario 'sast'): command injection and code injection."""
import subprocess


def ping(host: str) -> bytes:
    return subprocess.check_output("ping -c 1 " + host, shell=True)


def calc(expression: str):
    return eval(expression)
PY
      scenario_push "feat: add diagnostics helpers" ;;
    sonar)
      scenario_branch secops-matrix-python-api sonar
      cat > app/compare.py <<'PY'
"""DELIBERATELY BUGGY (lab scenario 'sonar'): both sides of the comparison are the same."""


def same_level(a: int, b: int) -> bool:
    return a == a
PY
      scenario_push "feat: add level comparison" ;;
    vuln-dep)
      scenario_branch secops-matrix-python-api vuln-dep
      echo "PyYAML==5.3" >> requirements.txt
      scenario_push "feat: read YAML risk profiles" ;;
    dockerfile)
      scenario_branch secops-matrix-node-api dockerfile
      awk '{print} /^WORKDIR/ && !d {print "WORKDIR app"; d=1}' Dockerfile > Dockerfile.new && mv Dockerfile.new Dockerfile
      scenario_push "build: use an app subfolder" ;;
    image-vuln)
      scenario_branch secops-matrix-python-api image-vuln
      sed -e 's#^FROM .*#FROM python:3.12.0-slim#' Dockerfile > Dockerfile.new && mv Dockerfile.new Dockerfile
      scenario_push "build: pin the old base image" ;;
    precommit)
      scenario_branch secops-matrix-node-api precommit
      printf '<<<<<<< HEAD\nleft over from a merge\n=======\n' > NOTES.md
      scenario_push "stuff" open-pr ;;
    health)
      scenario_branch secops-matrix-python-api health
      awk '{print} /^def healthz\(\) -> str:/ {print "    raise RuntimeError(\"lab scenario: health check broken\")"}' app/main.py > app/main.py.new && mv app/main.py.new app/main.py
      scenario_push "fix: tighten the health check" open-pr
      echo "    Merge the PR in Forgejo once the pre-merge check is green. Jenkins builds main, deploys to dev,"
      echo "    the health check fails and deploy.sh puts the previous release back. Then: ./lab.sh scenario undo health" ;;
    unsigned)
      log "Pushing an UNSIGNED image to the registry and pointing dev at it"
      dc exec -T docker sh -c 'docker pull -q python:3.12-alpine >/dev/null && docker tag python:3.12-alpine registry:5000/secops-matrix/python-api:unsigned && docker push -q registry:5000/secops-matrix/python-api:unsigned'
      [ -d "$W/secops-matrix-deploy/.git" ] || cmd_clone >/dev/null
      cd "$W/secops-matrix-deploy"; git fetch -q origin; git checkout -q -B main origin/main
      sed -e 's#^PYTHON_API_TAG=.*#PYTHON_API_TAG=unsigned#' envs/dev.env > envs/dev.env.new && mv envs/dev.env.new envs/dev.env
      git add -A; git commit -qm "chore(lab): deploy an unsigned python-api image"; git push -q origin main; cd "$LAB"
      jenkins_post "/job/secops-matrix-deploy/buildWithParameters?ACTION=deploy&ENV=dev"
      echo "    deploy started: $JK/job/secops-matrix-deploy/ -> expect '!! signature check failed' and no change on dev"
      echo "    then: ./lab.sh scenario undo unsigned" ;;
    undo)
      local what=${2:-}; [ -n "$what" ] || die "usage: ./lab.sh scenario undo <name>"
      if [ "$what" = unsigned ]; then
        cd "$W/secops-matrix-deploy"; git checkout -q main; git pull -q --ff-only origin main
        git revert --no-edit HEAD >/dev/null && git push -q origin main; cd "$LAB"; ok "dev tag reverted"
      else
        local r
        for r in $APPS; do
          if [ -d "$W/$r/.git" ] && git -C "$W/$r" ls-remote --exit-code --heads origin "demo/$what" >/dev/null 2>&1; then
            git -C "$W/$r" push -q origin --delete "demo/$what"; git -C "$W/$r" checkout -q main 2>/dev/null || true
            ok "deleted branch demo/$what in $r (Jenkins drops that branch job at the next scan)"
          fi
        done
        [ "$what" = health ] && echo "    If you merged the 'health' PR, revert it on main with a new PR (fix forward), like you would for real."
      fi ;;
    *) die "unknown scenario '$name' - ./lab.sh scenario list" ;;
  esac
}

case ${1:-help} in
  up)       cmd_up ;;
  urls)     cmd_urls ;;
  creds)    cmd_creds ;;
  clone)    cmd_clone ;;
  scenario) shift; cmd_scenario "$@" ;;
  chat)     dc logs -f --no-log-prefix chat ;;
  status)   dc --profile full ps ;;
  logs)     shift; dc --profile full logs -f --tail=200 "$@" ;;
  down)     dc --profile full stop; echo "stopped (data kept). Start again with ./lab.sh up" ;;
  reset)    read -r -p "Delete ALL lab data, secrets and work/ clones? [y/N] " a; [ "$a" = y ] || exit 0
            dc --profile full down -v --remove-orphans; rm -rf "$S" "$W"; echo "lab removed" ;;
  help|*)   sed -n "2,10p" "$LAB/lab.sh" | sed 's/^# \{0,1\}//' ;;
esac
