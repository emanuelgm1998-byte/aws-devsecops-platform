"""Check release files, workflow pins, schema and relative documentation links."""
from pathlib import Path
import json
import re
import sys
from urllib.parse import unquote

from jsonschema import Draft202012Validator
import yaml

ROOT = Path(__file__).resolve().parent.parent


def main():
    exceptions = []
    versions = json.loads((ROOT / "versions.lock").read_bytes())
    actions = versions["gitHub_actions"]
    Draft202012Validator.check_schema(json.loads((ROOT / "config/schema.json").read_bytes()))
    workflows = sorted((ROOT / ".github/workflows").glob("*.yml"))
    if len(workflows) < 8:
        exceptions.append("Missing workflow entry points.")
    for workflow in workflows:
        definition = yaml.load(workflow.read_bytes(), Loader=yaml.BaseLoader)
        if not isinstance(definition, dict) or not all(key in definition for key in ("on", "jobs", "permissions")):
            exceptions.append(f"Invalid or over-privileged workflow: {workflow.name}")
            continue
        for use in re.findall(r"(?m)\buses:\s+([^\s]+)", workflow.read_text(encoding="utf-8")):
            if use.startswith("./"):
                if not (ROOT / use).is_file():
                    exceptions.append(f"Missing local workflow: {use}")
            else:
                action, _, commit = use.partition("@")
                if not re.fullmatch(r"[a-f0-9]{40}", commit) or actions.get(action, {}).get("sha") != commit:
                    exceptions.append(f"Invalid commit pin: {use}")
    docs = [*ROOT.glob("*.md"), *(ROOT / "docs").glob("*.md"), *(ROOT / "architecture").rglob("*.md")]
    for path in docs:
        for link in re.findall(r"\[[^\]]*\]\(([^ )]+)\)", path.read_text(encoding="utf-8")):
            relative = unquote(link.split("#")[0])
            if relative and "://" not in relative and not relative.startswith("mailto:"):
                destination = (path.parent / relative).resolve()
                if not destination.is_relative_to(ROOT) or not destination.exists():
                    exceptions.append(f"{path.name}: broken relative link {relative}")
    if exceptions:
        print("\n".join(exceptions), file=sys.stderr)
        return 1
    print(f"Validated {len(workflows)} workflow files, schema, and {len(docs)} Markdown files.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
