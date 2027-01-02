#!/usr/bin/env bash
# Linux CI only. No image push, application credentials or cloud deployment.
set -euo pipefail
image="${1:?A locally built image tag is required}"
mkdir -p .tools/image-security
scanner_dir="$(mktemp -d /tmp/refundradar-trivy.XXXXXX)"
trap 'rm -rf -- "$scanner_dir"' EXIT
curl --fail --location --retry 3 -o "$scanner_dir/trivy.tar.gz" https://github.com/aquasecurity/trivy/releases/download/v0.77.0/trivy_0.77.0_Linux-64bit.tar.gz
printf 'c9504e6ff8184b91e8e7266c84ad8538f76347f1e5488e07cb083855883cd9a6  %s/trivy.tar.gz\n' "$scanner_dir" | sha256sum --check
tar -xzf "$scanner_dir/trivy.tar.gz" -C "$scanner_dir" trivy
"$scanner_dir/trivy" --version
python scripts/image-inventory.py "$image" .tools/image-security/inventory.json
python scripts/review-tesseract-upstream.py .tools/image-security/upstream.json
"$scanner_dir/trivy" image --scanners vuln,secret --format json --output .tools/image-security/private-raw.json --timeout 10m "$image"
python scripts/review-image-security.py .tools/image-security/private-raw.json .tools/image-security/summary.json
