// Language profile -> default test command. Runs inside a throwaway container so agents stay clean.
def call(String type, String override = '') {
  if (override) { sh override; return }
  switch (type) {
    case 'node':
      sh 'docker run --rm -v "$PWD":/w -w /w node:20-alpine sh -c "npm ci && npm run lint && npm test"'; break
    case 'react':
      sh 'docker run --rm -v "$PWD":/w -w /w node:20-alpine sh -c "npm ci && CI=true npm test -- --watchAll=false && npm run build"'; break
    case 'python':
      sh 'docker run --rm -v "$PWD":/w -w /w python:3.12-slim sh -c "pip install -q -r requirements.txt -r requirements-dev.txt && ruff check . && pytest -q"'; break
    case 'nginx':
      // upstream hostnames only exist inside the cluster, so stub them for the syntax check
      sh 'docker run --rm --add-host frontend:127.0.0.1 --add-host node-api:127.0.0.1 --add-host python-api:127.0.0.1 -v "$PWD/nginx.conf":/etc/nginx/nginx.conf:ro -v "$PWD/conf.d":/etc/nginx/conf.d:ro nginx:1.27-alpine nginx -t'; break
    case 'db':
      sh 'docker run --rm -v "$PWD/migrations":/sql sqlfluff/sqlfluff:3 lint /sql --dialect postgres'; break
    default:
      error "langTest: unknown type '${type}'"
  }
}
