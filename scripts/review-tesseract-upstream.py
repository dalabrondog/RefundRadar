"""Fail closed on current upstream advisories for the pinned source component.

Trivy's OS package inventory must not be treated as coverage of a source build.
Only the simple numeric comparison ranges actually published by this vendor are
supported; a new syntax requires review, never an implicit unaffected result.
"""
import json
from pathlib import Path
import re
import sys
import urllib.request


def affected(version, expression):
    actual = tuple(map(int, version.split(".")))
    matches = []
    for part in expression.split(","):
        match = re.fullmatch(r"\s*(<=|>=|==|<|>)\s*(\d+\.\d+\.\d+)\s*", part)
        if not match:
            raise ValueError("Unsupported upstream affected-version syntax; review required")
        operator, value = match.groups()
        limit = tuple(map(int, value.split(".")))
        matches.append({"<=": actual <= limit, ">=": actual >= limit, "==": actual == limit,
                        "<": actual < limit, ">": actual > limit}[operator])
    return all(matches)


if __name__ == "__main__":
    metadata = json.loads(Path("security/tesseract-component.json").read_text())
    report = {"passed": False, "component": "tesseract", "version": metadata["version"], "advisories": []}
    output = Path(sys.argv[1])
    try:
        request = urllib.request.Request(
            "https://api.github.com/repos/tesseract-ocr/tesseract/security-advisories?per_page=100",
            headers={"User-Agent": "RefundRadar-security-review", "Accept": "application/vnd.github+json"},
        )
        with urllib.request.urlopen(request, timeout=40) as response:
            if 'rel="next"' in response.headers.get("Link", ""):
                raise ValueError("Upstream pagination requires review; incomplete evidence forbidden")
            advisories = json.load(response)
        if not isinstance(advisories, list) or len(advisories) < 29:
            raise ValueError("Incomplete upstream advisory evidence")
        for advisory in advisories:
            if advisory.get("withdrawn_at"):
                continue
            if not advisory.get("vulnerabilities"):
                raise ValueError("Missing affected versions; review required")
            for item in advisory["vulnerabilities"]:
                report["advisories"].append({
                    "id": advisory["ghsa_id"], "url": advisory["html_url"],
                    "affected_range": item["vulnerable_version_range"],
                    "patched_versions": item.get("patched_versions"),
                    "affected": affected(metadata["version"], item["vulnerable_version_range"]),
                })
        report["passed"] = not any(row["affected"] for row in report["advisories"])
    except Exception:
        report["error"] = "Upstream advisory review could not complete; deployment remains blocked."
    output.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"upstream_passed": report["passed"], "advisories_reviewed": len(report["advisories"])}))
    raise SystemExit(0 if report["passed"] else 1)
