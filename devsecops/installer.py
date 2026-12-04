"""Idempotent local dependency installation and existing repository integration."""
from pathlib import Path
import os
import sys

from .common import ROOT, PlatformError, run, workspace_path


def install(*, dry_run: bool) -> None:
    if not (sys.platform.startswith("linux") or sys.platform == "win32"):
        raise PlatformError("The supported operating systems are Windows and Linux.")
    if not (sys.version_info >= (3, 10) and sys.version_info < (3, 15)):
        raise PlatformError("Install Python 3.10–3.14 before continuing.")
    venv = workspace_path(ROOT, ".venv")
    python = venv / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    print(f"Local Python environment: {venv}")
    if dry_run:
        return
    if not python.is_file():
        run([sys.executable, "-m", "venv", str(venv)])
    run([str(python), "-m", "pip", "--isolated", "install", "--disable-pip-version-check",
         "--index-url", "https://pypi.org/simple", "--require-hashes",
         "--requirement", str(ROOT / "requirements.txt")], timeout=900)
    print(f"Run platform commands with {python} -m devsecops")


def integrate(target: Path, *, dry_run: bool, component: str = "quality") -> None:
    target = target.resolve()
    if not (target / ".git").exists() or target == ROOT:
        raise PlatformError("Select an existing Git worktree outside the platform directory.")
    if ROOT.is_relative_to(target):
        raise PlatformError("Select a worktree that does not contain this platform.")
    from .packaging import considered

    filename = "platform-ci.yml" if component == "validation" else "platform-quality.yml"
    paths = {f".github/workflows/{filename}": ROOT / "pipelines/templates" / filename}
    if component == "quality":
        selected = ("devsecops", "config", "profiles", "security", "policies")
        support = [ROOT / name for name in ("versions.lock", "requirements.txt", "scripts/install_tools.py",
                                             "scripts/install_scanners.py")]
        for directory in selected:
            support.extend(p for p in (ROOT / directory).rglob("*")
                           if p.is_file() and considered(p.relative_to(ROOT)))
        paths.update({".devsecops-platform/" + path.relative_to(ROOT).as_posix(): path for path in sorted(support)})
    for relative, source in paths.items():
        destination = workspace_path(target, relative)
        if destination.exists() and destination.read_bytes() != source.read_bytes():
            raise PlatformError(f"Integration conflicts with existing file {relative}; preserve it and merge manually.")
        print(f"{'keep' if destination.exists() else 'add'} {relative}")
    if dry_run:
        return
    for relative, source in paths.items():
        destination = workspace_path(target, relative)
        destination.parent.mkdir(parents=True, exist_ok=True)
        try:
            with destination.open("xb") as stream:
                stream.write(source.read_bytes())
        except FileExistsError:
            if destination.read_bytes() != source.read_bytes():
                raise PlatformError(f"Concurrent edit detected in {relative}.") from None
