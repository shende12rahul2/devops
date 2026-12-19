#!/usr/bin/env bash
# Logic test for deploy.sh / rollback.sh / remote-deploy.sh (local mode) with a stubbed `docker` and a fake health endpoint.
# It proves ordering (pull -> db -> migrate -> up), health gating and auto-rollback. It does NOT start real containers.
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd); T=$(mktemp -d); SRV=""; trap '[ -n "$SRV" ] && kill "$SRV" 2>/dev/null; rm -rf "$T"; true' EXIT
mkdir -p "$T/bin" "$T/host"; PORT=${TEST_PORT:-18080}
cat > "$T/bin/docker" <<STUB
#!/usr/bin/env bash
echo "docker \$*" >> "$T/docker.log"
STUB
chmod +x "$T/bin/docker"; export PATH="$T/bin:$PATH" HEALTH_TIMEOUT=4

cp -r "$ROOT/." "$T/src" && cd "$T/src"
cat > envs/test.env <<EOT
ENV_NAME=test
REGISTRY=r.example/x
PUBLIC_PORT=$PORT
DEPLOY_HOST=
DEPLOY_DIR=$T/host
FRONTEND_TAG=A1
NODE_API_TAG=A1
PYTHON_API_TAG=A1
NGINX_PROXY_TAG=A1
DB_MIGRATIONS_TAG=A1
EOT
printf 'POSTGRES_USER=u\nPOSTGRES_PASSWORD=p\n' > "$T/host/secrets.env"
mkdir -p "$T/www" && echo ok > "$T/www/healthz"
export HEALTH_URL="http://127.0.0.1:$PORT/healthz"
python3 -m http.server "$PORT" --directory "$T/www" >/dev/null 2>&1 & SRV=$!; sleep 1
pass() { echo "PASS: $*"; }; fail() { echo "FAIL: $*"; exit 1; }

echo "--- 1. first deploy (healthy)"
./scripts/remote-deploy.sh test > "$T/out1.log" 2>&1 || { cat "$T/out1.log"; fail "deploy 1"; }
grep -q "FRONTEND_TAG=A1" "$T/host/release.env" && pass "release.env written"
python3 - "$T/docker.log" <<'PY' || fail "order"
import sys
l=[x for x in open(sys.argv[1]).read().splitlines()]
idx=lambda s:next(i for i,x in enumerate(l) if s in x)
assert idx(" pull")<idx("up -d --wait postgres")<idx("pg_dump")<idx("run --rm db-migrate")<idx("up -d --remove-orphans"), l
PY
pass "order: pull -> postgres -> backup -> migrate -> up"
ls "$T/host/backups/"test-*.dump >/dev/null && pass "database backup file written"

echo "--- 2. second deploy with new tags, but service is DOWN -> must roll back"
sed -i 's/_TAG=A1/_TAG=B2/' envs/test.env; kill "$SRV"; wait "$SRV" 2>/dev/null || true; SRV=""
if ./scripts/remote-deploy.sh test > "$T/out2.log" 2>&1; then cat "$T/out2.log"; fail "deploy should have failed"; fi
grep -q "rolling back" "$T/out2.log" && pass "failed health check triggered rollback"
grep -q "FRONTEND_TAG=A1" "$T/host/release.env" && pass "release.env restored to A1"
[ -f "$T/host/failed.env" ] && grep -q B2 "$T/host/failed.env" && pass "failed release kept as failed.env"

echo "--- 3. manual rollback command"
sed -i 's/_TAG=A1/_TAG=C3/' "$T/host/release.env"; cp "$T/host/release.env" "$T/host/release.keep"
./scripts/remote-deploy.sh test rollback > "$T/out3.log" 2>&1 || { cat "$T/out3.log"; fail "rollback"; }
grep -q "rolling back to" "$T/out3.log" && pass "rollback.sh ran"

echo "--- 4. missing secrets.env is refused"
rm "$T/host/secrets.env"
if ./scripts/remote-deploy.sh test > "$T/out4.log" 2>&1; then fail "should refuse"; fi
grep -q "secrets.env missing" "$T/out4.log" && pass "refuses to deploy without secrets.env"
echo "--- 5. unsigned image is refused before anything changes"
printf 'POSTGRES_USER=u\nPOSTGRES_PASSWORD=p\n' > "$T/host/secrets.env"
printf '#!/usr/bin/env bash\necho "cosign $*" >> "%s/cosign.log"; exit 1\n' "$T" > "$T/bin/cosign"; chmod +x "$T/bin/cosign"
: > "$T/docker.log"
if COSIGN_PUB=/dev/null ./scripts/remote-deploy.sh test > "$T/out5.log" 2>&1; then cat "$T/out5.log"; fail "unsigned image accepted"; fi
grep -q "signature check failed" "$T/out5.log" && pass "unsigned image refused"
! grep -q " pull" "$T/docker.log" && pass "nothing was pulled"
echo "ALL TESTS PASSED"
