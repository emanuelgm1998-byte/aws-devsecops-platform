"""Workspace, process and file primitives."""
from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent.parent


class PlatformError(Exception):
    """An expected, actionable platform failure."""


def workspace_path(root: Path, relative: str) -> Path:
    path = (root / relative).resolve()
    if not path.is_relative_to(root.resolve()):
        raise PlatformError("Path must remain inside the selected workspace.")
    return path


def write_atomic(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as file:
        temporary = Path(file.name)
        try:
            file.write(data)
            file.close()
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


def json_bytes(value: object) -> bytes:
    return (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()


def executable(name: str) -> str | None:
    suffix = ".exe" if os.name == "nt" else ""
    local = ROOT / ".tools" / "bin" / (name + suffix)
    scanner = ROOT / ".tools" / "python" / name / ("Scripts" if os.name == "nt" else "bin") / (name + suffix)
    for path in (local, scanner):
        if path.is_file():
            return str(path)
    return shutil.which(name)


def run(args: list[str], *, cwd: Path = ROOT, env=None, timeout: int = 300,
        capture: bool = False, allowed: tuple[int, ...] = (0,)) -> subprocess.CompletedProcess:
    binary = executable(args[0])
    if not binary:
        raise PlatformError(f"Required executable is missing: {args[0]}")
    if Path(binary).suffix.lower() in {".cmd", ".bat", ".ps1"}:
        raise PlatformError(f"Use a native executable for {args[0]} to avoid shell interpretation.")
    try:
        process = subprocess.run(
            [binary, *args[1:]], cwd=cwd, env=env, timeout=timeout, check=False,
            capture_output=capture, text=True, encoding="utf-8", errors="replace",
        )
    except subprocess.TimeoutExpired as exc:
        raise PlatformError(f"{args[0]} exceeded {timeout} seconds.") from exc
    if process.returncode not in allowed:
        raise PlatformError(f"{args[0]} exited with code {process.returncode}.")
    return process


def terraform_environment(path: Path, *, cloud: bool = False) -> dict[str, str]:
    path.mkdir(parents=True, exist_ok=True)
    empty = path / "empty"
    write_atomic(empty, b"")
    cli_config = path / "terraform.rc"
    write_atomic(cli_config, b"disable_checkpoint = true\n")
    inherited = {
        "PATH", "PATHEXT", "SYSTEMROOT", "SYSTEMDRIVE", "WINDIR", "TEMP", "TMP",
        "TMPDIR", "HOME", "USERPROFILE", "APPDATA", "LOCALAPPDATA", "COMSPEC",
        "LANG", "LC_ALL", "SSL_CERT_FILE", "SSL_CERT_DIR", "HTTPS_PROXY", "HTTP_PROXY", "NO_PROXY",
    }
    if cloud:
        inherited |= {"AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "AWS_SESSION_TOKEN"}
    env = {key: value for key, value in os.environ.items() if key.upper() in inherited}
    env.update(AWS_CONFIG_FILE=str(empty), AWS_SHARED_CREDENTIALS_FILE=str(empty),
               BOTO_CONFIG=str(empty), AWS_EC2_METADATA_DISABLED="true",
               AWS_PAGER="", AWS_CLI_AUTO_PROMPT="off", TF_IN_AUTOMATION="1", PYTHONIOENCODING="utf-8",
               TF_INPUT="0", TF_CLI_CONFIG_FILE=str(cli_config.resolve()))
    if not cloud:
        env.update(AWS_ENDPOINT_URL="http://127.0.0.1:1",
                   AWS_ENDPOINT_URL_STS="http://127.0.0.1:1")
    return env
