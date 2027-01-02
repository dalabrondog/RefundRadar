"""Make an individual owner-review row for EVERY remaining package/advisory.

Inputs are a sanitized Trivy summary and an explicitly downloaded official
Debian tracker snapshot. Offline analysis only; never changes the security gate.
Vendor status does not by itself prove this application's reachability or safety.
"""
import csv
import hashlib
import json
from pathlib import Path
import re
import sys


def exposure(package, source):
    if package == "pillow":
        return "Untrusted supported images enter Pillow in disposable OCR workers; ImageMath is unused. Review upstream Pillow advisory against the actual PyPI version, not Debian's separate package."
    if package == "pip":
        return "Installation tooling; no request-time package installation. Remove from finished runtime rather than waive its findings."
    if source in {"tesseract", "leptonlib", "libpng1.6", "zlib", "libjpeg-turbo", "libwebp", "openjpeg2", "tiff", "libxml2", "libarchive"}:
        return "OCR/native dependency. Public PNG/JPEG/WebP is validated before decode; Tesseract receives generated PNG, not original uploads. Other formats are rejected. Bounds reduce impact but do not establish per-advisory unreachability."
    if source in {"openssl", "gnutls28", "curl", "krb5", "cyrus-sasl2", "openldap"}:
        return "Networking/TLS or transitive native dependency. Backend uses HTTPS/cloud SDKs; exact linked-library feature and advisory reachability require individual review. No cryptographic protections are weakened."
    if source in {"apt", "dpkg", "bash", "dash", "coreutils", "diffutils", "findutils", "gzip", "tar", "sed", "perl", "shadow", "util-linux", "login.defs"}:
        return "Base/build utility, not directly invoked by normal backend request handlers. Retained executable/library and transitive use still require review; presence is not automatically waived."
    return "Shared native/base dependency. Backend, OCR or ONNX may load it transitively; exact advisory-specific reachability is not yet established. No exemption approved."


def rows(report, tracker):
    ids = {v["VulnerabilityID"] for v in report["vulnerabilities"]}
    vendor = {}
    for source, advisories in tracker.items():
        for ident, info in advisories.items():
            if ident in ids:
                vendor.setdefault(ident, {})[source] = info.get("releases", {}).get("trixie", {})
    for v in report["vulnerabilities"]:
        package, ident = v["PkgName"], v["VulnerabilityID"]
        source = v.get("SrcName") or package
        # Binary/source names verified against packages.debian.org/trixie.
        # Keep GCC's alias limited to the measured 14.x runtime packages.
        if not v.get("SrcName"):
            source = {"libgnutls30t64": "gnutls28", "libldap2": "openldap", "perl-base": "perl"}.get(package, source)
            if package in {"gcc-14-base", "libatomic1", "libgcc-s1", "libgomp1", "libstdc++6"} and re.match(r"(?:\d+:)?14\.", v["InstalledVersion"]):
                source = "gcc-14"
        candidates = vendor.get(ident, {})
        data = candidates.get(source, {})
        if not data and len(candidates) == 1 and package not in {"pillow", "pip"}:
            source, data = next(iter(candidates.items()))
        # PyPI installations and Debian source packages can have different fixes.
        if package in {"pillow", "pip"}:
            data = {}
        yield {
            "advisory": ident, "binary_package": package, "source_package": source,
            "installed": v["InstalledVersion"], "scanner_fixed_version": v.get("FixedVersion") or "not listed",
            "scanner_severity": v["Severity"], "scanner_status": v.get("Status") or "not captured",
            "vendor_trixie_status": data.get("status", "not established for this package"),
            "vendor_trixie_fixed_version": data.get("fixed_version", "not listed"),
            "vendor_urgency": data.get("urgency", "not captured"),
            "vendor_no_dsa_note": data.get("nodsa", ""),
            "vendor_source": "https://security-tracker.debian.org/tracker/" + ident if package not in {"pillow", "pip"} else v.get("PrimaryURL", ""),
            "scanner_source": v.get("PrimaryURL", ""),
            "binary_source_metadata": "https://packages.debian.org/trixie/" + package,
            "exposure_review": exposure(package, source),
            "owner_decision": "UNAPPROVED; deployment remains blocked",
        }


if __name__ == "__main__":
    summary, snapshot, output = map(Path, sys.argv[1:])
    report, tracker = json.loads(summary.read_text()), json.loads(snapshot.read_text())
    result = list(rows(report, tracker))
    assert len(result) == report["vulnerability_count"], "Do not omit findings."
    with output.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(result[0]) if result else ["advisory"])
        writer.writeheader()
        writer.writerows(result)
    print(json.dumps({"rows": len(result), "debian_snapshot_sha256": hashlib.sha256(snapshot.read_bytes()).hexdigest(), "exceptions_created": False}))
