"""Install release binaries verified against the product lock."""
from __future__ import annotations

import argparse
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import platform
import sys
import tarfile
import tempfile
from urllib.request import Request, urlopen
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent.parent


def download(asset: dict) -> bytes:
    last_error = None
    for url, accept in ((asset["url"], "application/octet-stream"), (asset["api"], "application/octet-stream")):
        try:
            request = Request(url, headers={"Accept": accept, "User-Agent": "platform-release-toolchain/1.0"})
            with urlopen(request, timeout=90) as response:
                content = response.read(256 * 1024 * 1024 + 1)
            if sha256(content).hexdigest() != asset["sha256"]:
                raise ValueError("Release archive SHA-256 does not match the lock.")
            return content
        except (OSError, ValueError) as error:
            last_error = error
    raise RuntimeError(f"Could not download verified {asset['url']}: {last_error}")


def binary(asset: dict, content: bytes, filename: str) -> bytes:
    url = asset["url"]
    if url.endswith(".zip"):
        with ZipFile(BytesIO(content)) as archive:
            members = [member for member in archive.namelist() if Path(member).name.lower() == filename]
            if len(members) == 1:
                return archive.read(members[0])
    elif url.endswith(".tar.gz"):
        with tarfile.open(fileobj=BytesIO(content), mode="r:gz") as archive:
            members = [member for member in archive.getmembers() if member.isfile() and Path(member.name).name == filename]
            if len(members) == 1:
                stream = archive.extractfile(members[0])
                if stream is not None:
                    return stream.read()
    else:
        return content
    raise RuntimeError(f"Expected one regular member {filename} in {url}")


def main() -> int:
    lock = json.loads((ROOT / "versions.lock").read_bytes())
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tools", nargs="+", choices=sorted(lock["binary_tools"]))
    args = parser.parse_args()
    if platform.machine().lower() not in {"amd64", "x86_64"} or sys.platform not in {"win32", "linux"}:
        parser.error("Binary installation supports Windows and Linux on x86-64.")
    host = "windows" if sys.platform == "win32" else "linux"
    output = ROOT / ".tools" / "bin"
    if not output.resolve().is_relative_to(ROOT):
        parser.error("Tool directory must remain inside the workspace.")
    output.mkdir(parents=True, exist_ok=True)
    for tool in args.tools:
        spec = lock["binary_tools"][tool]
        asset = spec[host]
        filename = tool + (".exe" if host == "windows" else "")
        path = output / filename
        marker = path.with_suffix(path.suffix + ".sha256")
        if path.is_file() and marker.is_file():
            signature = f"{asset['sha256']} {sha256(path.read_bytes()).hexdigest()}"
            if signature == marker.read_text(encoding="utf-8"):
                print(f"{tool} {spec['version']} already installed", flush=True)
                continue
        content = binary(asset, download(asset), filename)
        with tempfile.TemporaryDirectory(dir=output) as temporary:
            staged = Path(temporary) / filename
            staged.write_bytes(content)
            staged.chmod(0o755)
            staged.replace(path)
        marker.write_text(f"{asset['sha256']} {sha256(content).hexdigest()}", encoding="utf-8")
        print(f"{tool} {spec['version']} installed", flush=True)
    if os.environ.get("GITHUB_PATH"):
        with Path(os.environ["GITHUB_PATH"]).open("a", encoding="utf-8") as stream:
            print(output, file=stream)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
