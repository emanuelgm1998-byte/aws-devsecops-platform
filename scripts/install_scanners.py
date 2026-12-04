"""Install Python scanners into separate local environments."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent


def main():
    pins = json.loads((ROOT / "versions.lock").read_bytes())["python_scanners"]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scanners", nargs="+", choices=sorted(pins))
    args = parser.parse_args()
    for name in args.scanners:
        directory = ROOT / ".tools" / "python" / name
        if not directory.resolve().is_relative_to(ROOT):
            parser.error("Scanner paths must remain inside the workspace.")
        python = directory / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        if not python.is_file():
            created = subprocess.run([sys.executable, "-m", "venv", str(directory)], check=False)
            if created.returncode:
                return created.returncode
        result = subprocess.run([str(python), "-m", "pip", "--isolated", "install", "--disable-pip-version-check",
                                 "--index-url", "https://pypi.org/simple", f"{name}=={pins[name]}"], check=False)
        if result.returncode:
            return result.returncode
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
