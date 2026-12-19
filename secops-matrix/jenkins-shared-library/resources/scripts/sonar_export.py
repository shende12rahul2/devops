"""Export open SonarQube issues and security hotspots to DefectDojo's "Generic Findings Import" JSON.

    python sonar_export.py <output.json>

Environment: SONAR_HOST_URL, SONAR_TOKEN (needs Browse on the project), SONAR_PROJECT_KEY.
Standard library only. Why not DefectDojo's own SonarQube connector: it needs a per-product API configuration,
and Community Edition analyses every branch under its own project key, so a plain export is simpler and works per branch.
"""
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

BASE = os.environ["SONAR_HOST_URL"].rstrip("/")
KEY = os.environ["SONAR_PROJECT_KEY"]
HEADERS = {"Authorization": f"Bearer {os.environ['SONAR_TOKEN']}"}

LEGACY = {"BLOCKER": "Critical", "CRITICAL": "High", "MAJOR": "Medium", "MINOR": "Low", "INFO": "Info"}
IMPACT = {"BLOCKER": "Critical", "HIGH": "High", "MEDIUM": "Medium", "LOW": "Low", "INFO": "Info"}
HOTSPOT = {"HIGH": "High", "MEDIUM": "Medium", "LOW": "Low"}
ORDER = ["Info", "Low", "Medium", "High", "Critical"]


def get(path, params):
    url = f"{BASE}{path}?{urllib.parse.urlencode(params)}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=60) as r:
        return json.loads(r.read())


def paged(path, params, key):
    page = 1
    while True:
        data = get(path, {**params, "ps": 500, "p": page})
        items = data.get(key, [])
        yield from items
        total = data.get("paging", {}).get("total", data.get("total", 0))
        if page * 500 >= total or not items:
            return
        page += 1


def severity(issue):
    worst = None
    for imp in issue.get("impacts", []):
        s = IMPACT.get(imp.get("severity", ""))
        if s and (worst is None or ORDER.index(s) > ORDER.index(worst)):
            worst = s
    return worst or LEGACY.get(issue.get("severity", ""), "Medium")


def file_of(component):
    return component.split(":", 1)[1] if ":" in component else component


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "sonarqube.json"
    findings = []
    for i in paged("/api/issues/search", {"componentKeys": KEY, "resolved": "false"}, "issues"):
        kind = i.get("type", "") or ",".join(q.get("softwareQuality", "") for q in i.get("impacts", []))
        findings.append({
            "title": f"{i.get('message', 'Sonar issue')[:180]}",
            "severity": severity(i),
            "description": f"SonarQube {kind} - rule {i.get('rule')}\n\n{i.get('message', '')}\n\n"
                           f"{BASE}/project/issues?id={urllib.parse.quote(KEY)}&open={i.get('key')}",
            "file_path": file_of(i.get("component", "")),
            "line": i.get("line"),
            "vuln_id_from_tool": i.get("rule"),
            "unique_id_from_tool": i.get("key"),
            "static_finding": True,
            "dynamic_finding": False,
        })
    try:
        hotspots = list(paged("/api/hotspots/search", {"project": KEY, "status": "TO_REVIEW"}, "hotspots"))
    except urllib.error.HTTPError:
        hotspots = list(paged("/api/hotspots/search", {"projectKey": KEY, "status": "TO_REVIEW"}, "hotspots"))
    for h in hotspots:
        findings.append({
            "title": f"Security hotspot: {h.get('message', '')[:160]}",
            "severity": HOTSPOT.get(h.get("vulnerabilityProbability", ""), "Medium"),
            "description": f"SonarQube security hotspot ({h.get('securityCategory')}) - rule {h.get('ruleKey')}\n\n"
                           f"{BASE}/security_hotspots?id={urllib.parse.quote(KEY)}&hotspots={h.get('key')}",
            "file_path": file_of(h.get("component", "")),
            "line": h.get("line"),
            "vuln_id_from_tool": h.get("ruleKey"),
            "unique_id_from_tool": h.get("key"),
            "static_finding": True,
            "dynamic_finding": False,
        })
    for f in findings:
        if f["line"] is None:
            del f["line"]
    with open(out, "w") as fh:
        json.dump({"findings": findings}, fh, indent=1)
    print(f"SonarQube export: {len(findings)} open issues/hotspots for {KEY} -> {out}")


if __name__ == "__main__":
    main()
