"""Enforce Conventional Commits so changelogs and release tooling can rely on them."""
import re
import sys

RX = re.compile(r"^(feat|fix|chore|docs|refactor|test|ci|perf)(\([\w-]+\))?!?: .{3,72}$")


def main(msg_file: str) -> int:
    first = open(msg_file, encoding="utf-8").read().splitlines()[0]
    if first.startswith("Merge ") or RX.match(first):
        return 0
    print(f"Bad commit message: {first!r}")
    print("Expected: <type>(<scope>): <summary>   e.g. feat(score): add batch endpoint")
    print("Types: feat fix chore docs refactor test ci perf")
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
