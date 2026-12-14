"""Create and verify a deterministic, allowlisted product ZIP."""
from __future__ import annotations

import os
import tempfile
from hashlib import sha256
from io import BytesIO
from pathlib import Path, PurePosixPath
from zipfile import ZIP_STORED, ZipFile, ZipInfo

from . import __version__
from .common import ROOT, PlatformError, write_atomic

TREES = {".github", "architecture", "assets", "config", "devsecops", "docs", "examples", "pipelines",
         "policies", "profiles", "scripts", "security", "terraform", "tests"}
SUFFIXES = {".css", ".hcl", ".html", ".json", ".lock", ".md", ".mmd", ".ps1", ".py", ".rego",
            ".sh", ".svg", ".tf", ".toml", ".txt", ".yaml", ".yml"}
ROOT_FILES = {".editorconfig", ".gitattributes", ".gitignore", "LICENSE", "Makefile", "manifest.json",
              "versions.lock", "requirements.txt", "pyproject.toml"}
DOCS = {"COMMERCIAL-BRIEF.md", "COMMERCIAL-BRIEF.es.md", "CHANGELOG.md", "CONTRIBUTING.md", "COST-ESTIMATION.md", "FINAL-ENGINEERING-REPORT.md",
        "IMPLEMENTATION-STATUS.md", "PRODUCT.md", "QUICKSTART.md", "README.es.md", "README.md",
        "RELEASE-NOTES.md", "SECURITY.md"}


def considered(path: Path) -> bool:
    parts = path.parts
    name = path.name
    if len(parts) == 1:
        return name in ROOT_FILES | DOCS
    if any(part in {"__pycache__", ".terraform", ".git", ".venv", ".platform", "dist"}
           for part in parts) or any(token in name.lower() for token in (".tfvars", ".tfstate", ".tfplan", ".local.")):
        return False
    if path.as_posix() in {"config/platform.yaml", "security/exceptions.json"}:
        return False
    return (parts[0] in TREES and
            (path.suffix in SUFFIXES
             or (path.suffix == ".png" and (parts[0] == "assets" or parts[:2] == ("architecture", "diagrams")))
             or name in {".terraform.lock.hcl", "Dockerfile", ".dockerignore"}))


def package(output: Path, *, sbom: Path | None = None) -> Path:
    entries = {}
    paths = list(ROOT.iterdir())
    for tree in TREES:
        for base, dirs, names in os.walk(ROOT / tree):
            dirs[:] = [name for name in dirs if not name.startswith(".") and name != "__pycache__"]
            paths.extend(Path(base) / name for name in names)
    for candidate in paths:
        relative = candidate.relative_to(ROOT)
        if considered(relative) and candidate.is_file():
            if candidate.is_symlink() or not candidate.resolve().is_relative_to(ROOT):
                raise PlatformError(f"Unexpected linked source: {relative.as_posix()}.")
            entries[relative.as_posix()] = candidate.read_bytes()
    if sbom:
        import json
        content = sbom.read_bytes()
        inventory = json.loads(content)
        if inventory.get("spdxVersion") != "SPDX-2.3" or not inventory.get("creationInfo", {}).get("creators"):
            raise PlatformError("Provide a generated SPDX 2.3 SBOM.")
        entries["SBOM.spdx.json"] = content
    entries["CONTENTS.sha256"] = "".join(
        f"{sha256(data).hexdigest()}  {name}\n" for name, data in sorted(entries.items())
    ).encode()
    output.mkdir(parents=True, exist_ok=True)
    destination = output / f"aws-devsecops-platform-v{__version__}.zip"
    with tempfile.NamedTemporaryFile(dir=output, delete=False) as stream:
        temporary = Path(stream.name)
    try:
        with ZipFile(temporary, "w", compression=ZIP_STORED) as archive:
            for name, data in sorted(entries.items()):
                info = ZipInfo(name, (1980, 1, 1, 0, 0, 0))
                mode = 0o755 if name.endswith(".sh") else 0o644
                info.create_system = 3
                info.external_attr = (0o100000 | mode) << 16
                archive.writestr(info, data)
        verify(temporary)
        temporary.replace(destination)
    finally:
        temporary.unlink(missing_ok=True)
    digest = sha256(destination.read_bytes()).hexdigest()
    write_atomic(output / "checksums.sha256", f"{digest}  {destination.name}\n".encode())
    return destination


def verify(path: Path, *, extract_to: Path | None = None, expected_sha256: str | None = None) -> None:
    source: Path | BytesIO = path
    if expected_sha256 is not None:
        # Verify and extract the same snapshot, even if the file on disk changes.
        content = path.read_bytes()
        if sha256(content).hexdigest() != expected_sha256.lower():
            raise PlatformError("ZIP SHA-256 does not match the expected digest.")
        source = BytesIO(content)
    with ZipFile(source) as archive:
        names = archive.namelist()
        if len(names) != len(set(names)) or archive.testzip():
            raise PlatformError("ZIP contains duplicates or corrupt content.")
        required = {"manifest.json", "versions.lock", "requirements.txt", "README.md", "README.es.md",
                    "config/schema.json", "devsecops/__main__.py", "terraform/bootstrap/main.tf",
                    "terraform/workload/main.tf", ".github/workflows/ci.yml", "CONTENTS.sha256"}
        if not required.issubset(names):
            raise PlatformError("ZIP is missing required release source files.")
        manifest = archive.read("CONTENTS.sha256").decode()
        sums = {}
        for line in manifest.splitlines():
            digest, name = line.split("  ", 1)
            relative = PurePosixPath(name)
            if (relative.is_absolute() or relative.as_posix() != name or ".." in relative.parts or ":" in name or "\\" in name or
                    name in sums or not (considered(Path(name)) or name == "SBOM.spdx.json")):
                raise PlatformError("Unexpected path in ZIP manifest.")
            sums[name] = digest
        if set(names) != set(sums) | {"CONTENTS.sha256"}:
            raise PlatformError("ZIP manifest does not match archive content.")
        if any(sha256(archive.read(name)).hexdigest() != digest for name, digest in sums.items()):
            raise PlatformError("File integrity verification failed.")
        if extract_to:
            if extract_to.exists() and any(extract_to.iterdir()):
                raise PlatformError("Use an empty extraction destination.")
            archive.extractall(extract_to)
