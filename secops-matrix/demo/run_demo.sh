#!/usr/bin/env bash
# Narrated dev -> deploy walkthrough. Output is parsed by player.html to make the video.
# Markers: ##CHAPTER, ##SAY (subtitle), ##NOTE (honesty flag), "$ cmd" (typed command).
# Usage: DEMO_WORKDIR=/tmp/x PATH=<dir with kustomize>:$PATH ./run_demo.sh
set -uo pipefail
SRC=$(cd "$(dirname "$0")/.." && pwd); HERE="$SRC/demo"
W=${DEMO_WORKDIR:?set DEMO_WORKDIR}; rm -rf "$W"; mkdir -p "$W/remotes"
export NO_COLOR=1 PRE_COMMIT_COLOR=never GIT_PAGER=cat PAGER=cat
chapter() { echo; echo "##CHAPTER $*"; }
say()     { echo "##SAY $*"; }
note()    { echo "##NOTE $*"; }
run()     { echo "\$ $*"; eval "$*"; return 0; }                 # always continue; failures are part of the story
edit()    { local f=$1 c; echo "\$ vim $f      # developer adds code"; c=$(cat); printf '%s\n' "$c" >> "$f"; echo "+++ $f"; printf '%s\n' "$c" | sed 's/^/+ /'; }

# ---------- silent seeding: two "GitHub" remotes (bare repos) ----------
git init -q --bare -b main "$W/remotes/python-api.git"; git init -q --bare -b main "$W/remotes/deploy.git"
seed() { # <src dir> <bare remote> <clone dir>
  mkdir -p "$3"; cp -r "$1/." "$3/"; find "$3" -name __pycache__ -o -name .pytest_cache -o -name .ruff_cache | xargs rm -rf
  (cd "$3" && git init -q -b main && git config user.name "Dev Engineer" && git config user.email dev@example.com \
    && git add -A && git commit -q -m "chore: initial import" && git remote add origin "$2" && git push -q origin main 2>/dev/null); }
seed "$SRC/secops-matrix-python-api" "$W/remotes/python-api.git" "$W/python-api"
seed "$SRC/secops-matrix-deploy"     "$W/remotes/deploy.git"     "$W/deploy"
(cd "$W/deploy" && git config user.name "Release Bot")
( cd "$W/deploy/overlays/dev" && kustomize build . > "$W/render-before.yaml" )

chapter "1|Starting point: two repos, one pipeline library"
say "Application code lives in secops-matrix-python-api. Deployment state lives in a separate repo. Both are plain Git remotes here."
cd "$W/python-api"
run "git remote -v"
run "git log --oneline"
run "ls -a | head -20"
say "First, install the Git hooks once per clone. This is what stops bad commits before they leave the laptop."
run "pre-commit install"
run "cat .pre-commit-config.yaml | grep -E '^ +(- id|name):'"

chapter "2|Developer writes code on a feature branch"
say "Never commit to main. Branch first, then add the feature and its test."
run "git checkout -b feature/batch-scoring"
edit app/main.py <<'PY'


class BatchIn(BaseModel):
    items: list[ScoreIn]


@app.post("/score/batch")
def score_batch(body: BatchIn) -> dict:
    scores = [score(i.likelihood, i.impact) for i in body.items]
    return {"scores": scores, "max": max(scores, default=0)}
PY
edit tests/test_score.py <<'PY'


def test_batch_endpoint():
    low = {"likelihood": "low", "impact": "low"}
    top = {"likelihood": "critical", "impact": "high"}
    r = TestClient(app).post("/score/batch", json={"items": [low, top]})
    assert r.json() == {"scores": [1, 12], "max": 12}
PY
say "Two typical slips: an unused import, and a credential pasted into a settings file."
sed -i '1a import os' app/main.py
printf 'AWS_SECRET = "AKIAIOSFODNN7EXAMPLE"\nREGION = "eu-west-1"\n' > app/settings.py
run "git status --short"

chapter "3|git commit is BLOCKED by the pre-commit hooks"
say "git add, then commit. Every hook runs against the staged files before the commit is created."
run "git add -A"
run "git commit -m 'feat(score): add batch scoring endpoint'"
say "Two hooks failed, so no commit exists. Nothing bad reached history. The log still shows only the initial import."
run "git log --oneline"

chapter "4|Fix the problems and commit again"
say "Remove the unused import and read the value from the environment instead of hardcoding it."
sed -i '/^import os$/d' app/main.py
printf 'import os\n\nAWS_REGION = os.environ.get("AWS_REGION", "eu-west-1")\n' > app/settings.py
run "git add -A"
say "A lazy commit message is rejected by the commit-msg hook, even when the code hooks pass."
run "git commit -m 'stuff'"
say "A Conventional Commit message passes. Tests, lint and secrets scan all pass first."
run "git commit -m 'feat(score): add batch scoring endpoint'"
run "git log --oneline"

chapter "5|Push the branch: CI validates the pull request"
run "git push -u origin feature/batch-scoring"
say "Jenkins Multibranch sees the new branch and runs the 3-line Jenkinsfile, which loads the shared library."
run "cat Jenkinsfile"
note "No Jenkins server here. ci_local.sh runs the same stages in the same order. Docker and Trivy stages are skipped and say so."
run "$HERE/ci_local.sh '$W/remotes/python-api.git' feature/batch-scoring python-api 41 '$W/remotes/deploy.git' '$W/ci-pr'"
say "Green check on the PR. Branch protection requires it, plus one review, before the merge button works."

chapter "6|Review approved: merge into main"
note "In real life this is the PR merge button. Same result as these commands."
run "git checkout -q main"
run "git merge --no-ff feature/batch-scoring -m 'Merge pull request #12 from feature/batch-scoring'"
run "git push origin main"
run "git log --oneline --graph"

chapter "7|CD begins: the main build updates the deploy repo"
say "Merging to main triggers the pipeline again. This time it also reaches the publish and bump stages."
run "$HERE/ci_local.sh '$W/remotes/python-api.git' main python-api 42 '$W/remotes/deploy.git' '$W/ci-main'"
say "The app pipeline's only write access is the dev overlay of the deployment repo. Look at exactly what it changed."
cd "$W/deploy" && git pull -q origin main
run "git log --oneline -3"
run "git show HEAD --stat --format='%an  %s'"
run "git show HEAD -- overlays/dev/kustomization.yaml | tail -9"

chapter "8|Deployment: Argo CD sees the new commit and syncs dev"
note "No cluster here. We render the manifests exactly as Argo CD would and diff before and after."
run "(cd overlays/dev && kustomize build . > '$W/render-after.yaml')"
run "diff '$W/render-before.yaml' '$W/render-after.yaml'"
say "In the cluster: PreSync Job runs the Flyway migration, then python-api pods roll out with readiness probes gating traffic."
run "kustomize build overlays/dev | grep -E 'image: .*python-api'"

chapter "9|Promotion: dev to staging by pipeline, prod by approval"
say "Promotion runs only from the deployment repo. It reads the exact tag from dev so the same artefact moves forward."
TAG=$(cd overlays/dev && kustomize build . | grep -o 'secops-matrix/python-api:[^" ]*' | head -1 | cut -d: -f2)
run "echo promoting python-api:$TAG dev '->' staging"
note "cosign verify is skipped here: images were never pushed or signed in this sandbox."
run "(cd overlays/staging && kustomize edit set image python-api=registry.example.com/secops-matrix/python-api:$TAG)"
run "kustomize build overlays/staging | grep -E 'image: .*python-api'"
run "git add -A && git commit -q -m 'promote(python-api): $TAG dev->staging' && git push -q origin main && git log --oneline -2"
say "Prod needs a human. The pipeline stops at an input step and only the release-managers group can approve it."
echo "[Pipeline] input: Promote python-api:$TAG to PROD?   (waiting for release-managers, 4h timeout)"

chapter "10|Rollback is just git revert"
say "Suppose staging shows errors. Revert the promotion commit; Argo CD converges back to the previous state."
run "git revert --no-edit HEAD"
run "git push -q origin main && git log --oneline -3"
run "kustomize build overlays/staging | grep -E 'image: .*python-api'"
say "That is the full path: commit, hooks, CI, merge, CD bump, GitOps sync, promotion, rollback. All of it is in Git history."
echo
echo "##END"
