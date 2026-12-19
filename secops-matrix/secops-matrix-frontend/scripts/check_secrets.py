"""Tiny secrets gate for pre-commit and CI. Jenkins additionally runs gitleaks."""
import re
import sys

PATTERNS = {
    "AWS access key id": re.compile(r"AKIA[0-9A-Z]{16}"),
    "Private key block": re.compile(r"-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    "Hardcoded credential": re.compile(
        r"(?i)(password|passwd|secret|token|api[_-]?key)\s*[:=]\s*[\"'][^\"']{6,}[\"']"
    ),
}


def main(paths: list[str]) -> int:
    bad = 0
    for path in paths:
        try:
            text = open(path, encoding="utf-8").read()
        except (OSError, UnicodeDecodeError):
            continue
        for lineno, line in enumerate(text.splitlines(), 1):
            for name, rx in PATTERNS.items():
                if rx.search(line):
                    print(f"{path}:{lineno}: possible {name}")
                    bad += 1
    if bad:
        print(f"\n{bad} potential secret(s) found. Move them to env vars / a secret store.")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
