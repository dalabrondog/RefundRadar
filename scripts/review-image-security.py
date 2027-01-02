"""Strict pre-deployment gate; never publish raw secret matches or image config.

The local-development dependency exceptions do not authorize public hosting.
An incomplete scan or any reported vulnerability/secret blocks deployment.
"""
import json
from pathlib import Path
import sys


def summarize(report):
    if report.get("SchemaVersion") != 2 or not isinstance(report.get("Results"), list):
        raise ValueError("Incomplete image scan; deployment remains blocked.")
    if not any(item.get("Class") == "os-pkgs" for item in report["Results"]):
        raise ValueError("Missing OS package scan; deployment remains blocked.")
    if not any(item.get("Type") == "python-pkg" for item in report["Results"]):
        raise ValueError("Missing Python package scan; deployment remains blocked.")
    vulnerabilities = []
    secrets = 0
    for result in report["Results"]:
        secrets += len(result.get("Secrets") or [])
        for item in result.get("Vulnerabilities") or []:
            entry = {key: item.get(key) for key in (
                "VulnerabilityID", "PkgName", "InstalledVersion", "FixedVersion", "Severity", "PrimaryURL",
                "SrcName", "SrcVersion", "Status", "SeveritySource", "VendorSeverity", "DataSource"
            )}
            entry.update(target_class=result.get("Class"), target_type=result.get("Type"))
            vulnerabilities.append(entry)
    return {
        "passed": not vulnerabilities and secrets == 0,
        "policy": "No reported image vulnerabilities or secrets; no development exceptions applied",
        "image_id": report.get("Metadata", {}).get("ImageID"),
        "scan_complete": True,
        "secret_findings": secrets,
        "vulnerability_count": len(vulnerabilities),
        "vulnerabilities": vulnerabilities,
        "limitations": "Scanner database coverage is not proof that all vulnerabilities are absent.",
    }


if __name__ == "__main__":
    value = summarize(json.loads(Path(sys.argv[1]).read_text()))
    Path(sys.argv[2]).write_text(json.dumps(value, indent=2) + "\n")
    # Only counts/status enter console output; raw scanner JSON stays private.
    print(json.dumps({key: value[key] for key in ("passed", "scan_complete", "secret_findings", "vulnerability_count")}))
    raise SystemExit(0 if value["passed"] else 1)
