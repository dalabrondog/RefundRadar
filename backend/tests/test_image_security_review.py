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


upstream_spec = importlib.util.spec_from_file_location(
    "upstream_review", Path(__file__).resolve().parents[2] / "scripts/review-tesseract-upstream.py"
)
upstream = importlib.util.module_from_spec(upstream_spec)
upstream_spec.loader.exec_module(upstream)


@pytest.mark.parametrize("version,expression,expected", [
    ("5.5.4", "<= 5.5.4", True),
    ("5.5.7", "<= 5.5.4", False),
    ("5.5.3", ">= 5.0.0, <= 5.5.4", True),
    ("5.5.7", ">= 5.0.0, <= 5.5.4", False),
])
def test_upstream_affected_version_boundaries(version, expression, expected):
    assert upstream.affected(version, expression) is expected


def test_unknown_upstream_range_cannot_be_treated_as_safe():
    with pytest.raises(ValueError):
        upstream.affected("5.5.7", "all versions")
