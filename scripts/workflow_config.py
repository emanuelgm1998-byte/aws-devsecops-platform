"""Validate a centrally supplied YAML profile before granting GitHub jobs AWS access."""
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from devsecops.common import PlatformError, write_atomic  # noqa: E402
from devsecops.configuration import load  # noqa: E402


def main():
    path = Path(os.environ["RUNNER_TEMP"]) / "deployment.yaml"
    write_atomic(path, os.environ["PLATFORM_CONFIGURATION_YAML"].encode())
    cfg = load(path)
    git = cfg["github"]
    expected = f"{git['organization']}/{git['repository']}"
    if (cfg["platform"]["mode"] != "deployment" or not cfg["deployment"]["enabled"]
            or os.environ["GITHUB_REPOSITORY"].casefold() != expected.casefold()
            or os.environ["GITHUB_REF"] != f"refs/heads/{git['branch']}"):
        raise PlatformError("AWS jobs require the configured repository, branch and deployment-mode YAML.")
    selected = os.environ.get("APPROVAL_ENVIRONMENT")
    if selected and cfg["aws"]["environment"] != selected:
        raise PlatformError("The configured AWS environment does not match the approved GitHub environment.")
    with Path(os.environ["GITHUB_OUTPUT"]).open("a", encoding="utf-8") as stream:
        for key, value in {
            "account": cfg["aws"]["account_id"], "region": cfg["aws"]["region"],
            "environment": cfg["aws"]["environment"],
        }.items():
            print(f"{key}={value}", file=stream)


if __name__ == "__main__":
    try:
        main()
    except (PlatformError, OSError, KeyError) as error:
        raise SystemExit(str(error)) from None
