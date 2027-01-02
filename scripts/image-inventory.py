"""Capture only public package/runtime facts from the CI-built image, never env."""
import json
from pathlib import Path
import subprocess
import sys

image, output = sys.argv[1:]


def docker(*args):
    return subprocess.check_output(["docker", *args], text=True, timeout=120).strip()


python = "import sys,importlib.metadata as m,json; print(json.dumps({'python':sys.version.split()[0],'packages':{d.metadata['Name']:d.version for d in m.distributions()}}))"
runtime = json.loads(docker("run", "--rm", "--network", "none", "--entrypoint", "python", image, "-c", python))
os_packages = docker("run", "--rm", "--network", "none", "--entrypoint", "dpkg-query", image, "-W", "-f=${binary:Package}\t${Version}\n")
value = {
    "image_id": docker("image", "inspect", image, "--format", "{{.Id}}"),
    "image_bytes": int(docker("image", "inspect", image, "--format", "{{.Size}}")),
    "runtime": runtime,
    "os_packages": dict(line.split("\t", 1) for line in os_packages.splitlines()),
    # Source-built native components are not assumed covered by dpkg/Trivy.
    "source_components": [json.loads(docker("run", "--rm", "--network", "none", "--entrypoint", "cat", image, "/opt/tesseract/source-component.json"))],
}
resource_evidence = Path(".tools/container-verification/result.json")
if resource_evidence.exists():
    tested = json.loads(resource_evidence.read_text())
    assert value["image_id"] == tested["image_id"] and value["image_bytes"] == tested["image_bytes"], "Security/resource evidence must refer to the exact same image"
    value["matches_resource_tested_image"] = True
Path(output).write_text(json.dumps(value, indent=2) + "\n")
print(json.dumps({"image_bytes": value["image_bytes"], "python": runtime["python"], "os_package_count": len(value["os_packages"])}))
