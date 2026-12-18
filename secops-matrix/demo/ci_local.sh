#!/usr/bin/env bash
# Local stand-in for Jenkins running standardPipeline(). Same stage names and order as the shared library.
# Real here: checkout, secrets scan, ruff, pytest, bandit, kustomize edit, git commit/push to the deploy repo.
# Skipped here (sandbox has no Docker/Trivy/cosign): image build, image scan, SBOM, push, sign.
# Usage: ci_local.sh <repo-url> <branch> <service> <build-number> <deploy-repo-url> <workspace>
set -uo pipefail
REPO_URL=$1 BRANCH=$2 NAME=$3 BUILD=$4 DEPLOY_URL=$5 WS=$6
stage() { echo; echo "[Pipeline] stage ($1)"; }
fail()  { echo "[Pipeline] stage ($1) FAILED"; echo "Finished: FAILURE"; exit 1; }
skip()  { echo "SKIPPED in sandbox -> $*"; }

echo "Started by multibranch scan: branch '$BRANCH'  (build #$BUILD)"
echo "Loading library secops-shared-lib@v1  ->  standardPipeline(name: '$NAME', type: 'python')"
stage "Checkout"
rm -rf "$WS" && git clone -q --branch "$BRANCH" "$REPO_URL" "$WS" && cd "$WS" || fail Checkout
SHA=$(git rev-parse --short=8 HEAD); TAG="$SHA-$BUILD"
echo "Checked out $BRANCH @ $SHA   IMAGE_TAG=$TAG"

stage "Secrets scan"
python3 scripts/check_secrets.py $(git ls-files) && echo "no secrets found" || fail "Secrets scan"

stage "Test"
ruff check . && python3 -m pytest -q || fail "Test"

stage "SAST + SCA"
bandit -q -r app -ll && echo "SAST (bandit stands in for Semgrep here): no medium/high findings" || fail "SAST"
skip "SCA: trivy fs --severity HIGH,CRITICAL --exit-code 1 ."

stage "Build image"
skip "docker build --pull -t registry.example.com/secops-matrix/$NAME:$TAG ."
stage "Image scan"
skip "trivy image --severity HIGH,CRITICAL --exit-code 1 registry.example.com/secops-matrix/$NAME:$TAG"

if [ "$BRANCH" != "main" ]; then
  echo; echo "[Pipeline] push / sign / deploy-repo bump: not run (branch '$BRANCH' is not main)"
  echo "Finished: SUCCESS"; exit 0
fi

stage "SBOM + push + sign"
skip "docker push, syft SBOM, cosign sign + attest  ($NAME:$TAG)"

stage "Update deploy repo (dev)"
D="$WS/../deploy-bump"; rm -rf "$D"
git clone -q "$DEPLOY_URL" "$D" && cd "$D/overlays/dev" || fail "Update deploy repo"
kustomize edit set image "$NAME=registry.example.com/secops-matrix/$NAME:$TAG"
cd "$D" && git config user.name jenkins-ci && git config user.email jenkins@example.com
git add -A && git commit -q -m "ci($NAME): $TAG -> dev [skip ci]" && git push -q origin main || fail "Update deploy repo"
echo "deploy repo updated: $NAME -> $TAG (dev overlay)"
echo; echo "Finished: SUCCESS"
