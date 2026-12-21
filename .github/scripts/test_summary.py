"""Turns a pytest junit.xml file into a short Markdown summary for the GitHub run page.

    python .github/scripts/test_summary.py results/junit.xml >> "$GITHUB_STEP_SUMMARY"
"""
from __future__ import annotations

import os
import sys
import xml.etree.ElementTree as ElementTree
from pathlib import Path


def main(path: Path) -> None:
    if not path.exists():
        print(f"### Tests\n\nNo results: {path} was not written (the run stopped before the tests).")
        return
    suite = ElementTree.parse(path).getroot()
    suite = suite.find("testsuite") if suite.tag == "testsuites" else suite
    assert suite is not None
    total, failed = int(suite.get("tests", 0)), int(suite.get("failures", 0)) + int(suite.get("errors", 0))
    skipped = int(suite.get("skipped", 0))
    profile = os.environ.get("TEST_PROFILE", "fast")

    print(f"### Tests ({profile} profile): {'failed' if failed else 'passed'}\n")
    print("| Passed | Failed | Skipped | Time |\n|---|---|---|---|")
    print(f"| {total - failed - skipped} | {failed} | {skipped} | {float(suite.get('time', 0)):.1f} s |\n")

    problems = [case for case in suite.iter("testcase")
                if case.find("failure") is not None or case.find("error") is not None]
    if problems:
        print("**Failed tests**\n")
        for case in problems:
            print(f"- `{case.get('classname')}.{case.get('name')}`")
        print()

    measured = [(prop.get("name"), prop.get("value")) for prop in suite.iter("property")
                if prop.get("name", "").endswith(("accuracy", "country"))]
    if measured:
        print("**Model quality**\n\n| Measure | Result |\n|---|---|")
        for name, value in measured:
            print(f"| {name} | {value} |")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
