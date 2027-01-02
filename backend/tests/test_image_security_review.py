"""Deployment evidence must fail closed and must never publish secret matches."""
import importlib.util
from pathlib import Path
import pytest

spec = importlib.util.spec_from_file_location(
    "image_review", Path(__file__).resolve().parents[2] / "scripts/review-image-security.py"
)
review = importlib.util.module_from_spec(spec)
spec.loader.exec_module(review)


def clean_report():
    return {"SchemaVersion": 2, "Results": [
        {"Class": "os-pkgs", "Type": "debian"},
        {"Class": "lang-pkgs", "Type": "python-pkg"},
    ]}


def test_complete_clean_scan_passes():
    assert review.summarize(clean_report())["passed"]


@pytest.mark.parametrize("severity", ["UNKNOWN", "LOW", "MEDIUM", "HIGH", "CRITICAL"])
def test_no_severity_or_unfixed_bypass(severity):
    report = clean_report()
    report["Results"][0]["Vulnerabilities"] = [{
        "VulnerabilityID": "TEST-ONLY", "Severity": severity, "FixedVersion": None
    }]
    result = review.summarize(report)
    assert not result["passed"] and result["vulnerability_count"] == 1


def test_secret_values_and_image_environment_never_enter_summary():
    report = clean_report()
    report["Results"].append({"Secrets": [{"Match": "synthetic-private-match"}]})
    report["Metadata"] = {"ImageConfig": {"Env": ["synthetic-private-environment"]}}
    result = review.summarize(report)
    assert not result["passed"] and result["secret_findings"] == 1
    assert "synthetic-private" not in str(result)


@pytest.mark.parametrize("report", [
    {}, {"SchemaVersion": 2, "Results": []},
    {"SchemaVersion": 2, "Results": [{"Class": "os-pkgs"}]},
    {"SchemaVersion": 2, "Results": [{"Type": "python-pkg"}]},
])
def test_incomplete_scans_fail_closed(report):
    with pytest.raises(ValueError):
        review.summarize(report)
