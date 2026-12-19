"""Upload CI scanner reports to DefectDojo (standard library only, runs in python:3.12-alpine).

    python defectdojo_upload.py <reports-dir>

Environment:
  DEFECTDOJO_URL   e.g. http://defectdojo:8080
  DD_TOKEN         API v2 token (Jenkins credential 'defectdojo-token')
  DD_PRODUCT       DefectDojo product = one per repo, e.g. secops-matrix-python-api
  DD_PRODUCT_TYPE  e.g. Secops-matrix
  DD_ENGAGEMENT    one per branch, e.g. "CI main"
  DD_BRANCH, DD_COMMIT, DD_BUILD, DD_BUILD_URL  optional build metadata

Each report becomes one test inside the engagement. /api/v2/reimport-scan/ with auto_create_context creates the
product, engagement and test the first time, and on later runs updates them and closes findings that disappeared.
Exit code: 0 if every existing report was accepted, 1 otherwise (the pipeline ignores it).
"""
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
import uuid
from datetime import date

# report file -> (DefectDojo parser name, test title shown in DefectDojo)
REPORTS = [
    ("gitleaks.json", "Gitleaks Scan", "Secrets - gitleaks"),
    ("semgrep.json", "Semgrep JSON Report", "SAST - Semgrep"),
    ("sonarqube.json", "Generic Findings Import", "SAST - SonarQube"),
    ("trivy-fs.json", "Trivy Scan", "SCA - Trivy dependencies"),
    ("osv.json", "OSV Scan", "SCA - OSV-Scanner"),
    ("hadolint.json", "Hadolint Dockerfile check", "Dockerfile - hadolint"),
    ("trivy-config.json", "Trivy Scan", "IaC - Trivy config"),
    ("trivy-image.json", "Trivy Scan", "Image - Trivy"),
    ("zap.xml", "ZAP Scan", "DAST - ZAP baseline"),
]


def multipart(fields, file_field, file_path):
    boundary = uuid.uuid4().hex
    parts = []
    for k, v in fields.items():
        parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
    with open(file_path, "rb") as fh:
        data = fh.read()
    name = os.path.basename(file_path)
    parts.append(
        f'--{boundary}\r\nContent-Disposition: form-data; name="{file_field}"; filename="{name}"\r\n'
        f"Content-Type: application/octet-stream\r\n\r\n".encode() + data + b"\r\n"
    )
    parts.append(f"--{boundary}--\r\n".encode())
    return b"".join(parts), f"multipart/form-data; boundary={boundary}"


def main():
    reports_dir = sys.argv[1] if len(sys.argv) > 1 else "reports"
    base = os.environ["DEFECTDOJO_URL"].rstrip("/")
    token = os.environ["DD_TOKEN"]
    product = os.environ["DD_PRODUCT"]
    common = {
        "product_type_name": os.environ.get("DD_PRODUCT_TYPE", "Secops-matrix"),
        "product_name": product,
        "engagement_name": os.environ.get("DD_ENGAGEMENT", "CI"),
        "auto_create_context": "true",
        "close_old_findings": "true",
        "deduplication_on_engagement": "true",
        "active": "true",
        "verified": "false",
        "minimum_severity": "Info",
        "scan_date": date.today().isoformat(),
    }
    for env_key, field in (("DD_BRANCH", "branch_tag"), ("DD_COMMIT", "commit_hash"),
                           ("DD_BUILD", "build_id"), ("DD_BUILD_URL", "source_code_management_uri")):
        if os.environ.get(env_key):
            common[field] = os.environ[env_key]

    ok = True
    found_any = False
    print(f"DefectDojo: product '{product}', engagement '{common['engagement_name']}'")
    for filename, scan_type, title in REPORTS:
        path = os.path.join(reports_dir, filename)
        if not os.path.isfile(path) or os.path.getsize(path) == 0:
            continue
        found_any = True
        body, ctype = multipart({**common, "scan_type": scan_type, "test_title": title}, "file", path)
        req = urllib.request.Request(f"{base}/api/v2/reimport-scan/", data=body, method="POST",
                                     headers={"Authorization": f"Token {token}", "Content-Type": ctype})
        try:
            with urllib.request.urlopen(req, timeout=300) as resp:
                result = json.loads(resp.read() or b"{}")
            stats = (result.get("statistics") or {}).get("after", {}).get("total", {})
            active = stats.get("active", "?")
            print(f"  OK   {title:<28} {filename:<18} test {result.get('test_id', result.get('test', '?'))}, active findings: {active}")
        except urllib.error.HTTPError as e:
            ok = False
            print(f"  FAIL {title:<28} {filename:<18} HTTP {e.code}: {e.read()[:400].decode(errors='replace')}")
        except Exception as e:  # network down, DNS, timeout
            ok = False
            print(f"  FAIL {title:<28} {filename:<18} {e}")
    if not found_any:
        print("  no reports found - nothing uploaded")
    query = urllib.parse.urlencode({"name": product})
    print(f"DefectDojo products: {base}/product?{query}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
