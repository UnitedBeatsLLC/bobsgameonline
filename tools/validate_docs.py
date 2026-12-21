#!/usr/bin/env python3
"""Validate the bobsgameonline governance suite.

Checks (all read-only):
  1. All 10 governance files exist and are non-empty.
  2. VERSION.md holds a single semver X.Y.Z line.
  3. CHANGELOG.md contains a matching [VERSION] entry with a date.
  4. README.md links the four sister repos and all nine governance docs.
  5. TODO.md mentions the doc validator (any path); a stale absolute
     path in TODO/HANDOFF/CHANGELOG is a warning, not a failure.

Usage: python tools/validate_docs.py [--root DIR]
Exit 0 when every check passes, 1 otherwise.
"""

import argparse
import re
import sys
from pathlib import Path

GOVERNANCE_DOCS = [
    "README.md",
    "VISION.md",
    "ROADMAP.md",
    "TODO.md",
    "MEMORY.md",
    "DEPLOY.md",
    "IDEAS.md",
    "CHANGELOG.md",
    "HANDOFF.md",
]

SISTERS = ["bobsgameonlinejava", "bobsgameweb", "okgame", "bg"]
SEMVER = re.compile(r"^\d+\.\d+\.\d+$")


def main() -> int:
    ap = argparse.ArgumentParser(description="Validate governance docs.")
    ap.add_argument("--root", default=".",
                    help="Repo root to validate (default: cwd).")
    args = ap.parse_args()
    root = Path(args.root)

    passed = 0
    failures: list[str] = []
    warnings: list[str] = []

    def check(name: str, ok: bool, detail: str = "") -> None:
        nonlocal passed
        if ok:
            passed += 1
            print(f"PASS {name}")
        else:
            msg = f"FAIL {name}" + (f": {detail}" if detail else "")
            failures.append(msg)
            print(msg)

    # 1. Presence + non-empty for the 9 docs plus VERSION.md.
    bodies: dict[str, str] = {}
    for doc in GOVERNANCE_DOCS + ["VERSION.md"]:
        p = root / doc
        check(f"exists:{doc}", p.is_file(),
              "missing file" if not p.exists() else "not a regular file")
        if p.is_file():
            text = p.read_text(encoding="utf-8", errors="replace")
            check(f"non-empty:{doc}", len(text.strip()) > 0, "file is blank")
            bodies[doc] = text

    # 2. VERSION.md is a single semver line.
    version = bodies.get("VERSION.md", "").strip()
    check("version:semver", bool(SEMVER.match(version)),
          f"VERSION.md holds {version!r}, want X.Y.Z")

    # 3. CHANGELOG has a matching dated entry for that version.
    changelog = bodies.get("CHANGELOG.md", "")
    entry = re.search(
        r"\[" + re.escape(version) + r"\]\s*-\s*(\d{4}-\d{2}-\d{2})",
        changelog,
    ) if version else None
    check("changelog:version-entry", entry is not None,
          f"no dated [{version}] entry")

    # 4. README cross-links sisters and governance docs.
    readme = bodies.get("README.md", "")
    for sister in SISTERS:
        check(f"readme:links-sister:{sister}", sister in readme,
              f"no mention of {sister}")
    for doc in GOVERNANCE_DOCS:
        if doc == "README.md":
            continue  # README need not link to itself.
        check(f"readme:links-doc:{doc}", doc in readme,
              f"no mention of {doc}")

    # 5. TODO references the validator; flag stale absolute paths anywhere.
    todo = bodies.get("TODO.md", "")
    check("todo:mentions-validator", "validate_docs" in todo,
          "TODO.md does not mention validate_docs")
    for stale_doc in ("TODO.md", "HANDOFF.md", "CHANGELOG.md"):
        if "/home/jules/" in bodies.get(stale_doc, ""):
            warnings.append(
                f"WARN {stale_doc}:stale-absolute-path: {stale_doc} still cites "
                "/home/jules/self_created_tools/validate_docs.py; "
                "prefer tools/validate_docs.py"
            )

    for w in warnings:
        print(w)

    total = passed + len(failures)
    print(f"{total} checks: {passed} passed, "
          f"{len(failures)} failed, {len(warnings)} warning(s)")
    if failures:
        print("failure(s): " + "; ".join(failures))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
