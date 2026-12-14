"""Credential-isolated checks and a result model shared by CLI and CI."""
from __future__ import annotations

import json
import os
import sys
import tempfile
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path

from .common import ROOT, PlatformError, executable, run, terraform_environment, workspace_path
from .configuration import render


@dataclass(frozen=True)
class Check:
    name: str
    state: str
    detail: str
    severity: str = ""
    findings: dict[str, int] | None = None


def execute(name: str, args: list[str], *, cwd=ROOT, env=None, timeout=600, summarize=None) -> Check:
    if not executable(args[0]):
        return Check(name, "skipped", f"Missing executable: {args[0]}")
    try:
        result = run(args, cwd=cwd, env=env, timeout=timeout, capture=True, allowed=(0, 1, 2, 3, 4, 5, 123))
    except PlatformError as exc:
        return Check(name, "failed", str(exc), "error")
    state = "passed" if result.returncode == 0 else "failed"
    print(f"{name}: {state}", flush=True)
    if state == "failed" and name in {"python tests", "terraform format", "terraform validate", "terraform tests",
                                    "terraform init", "workflow syntax", "python lint", "action syntax",
                                    "policy tests", "PowerShell syntax", "Bash syntax"}:
        print((result.stdout + result.stderr)[-7000:].strip(), file=sys.stderr)
    detail = f"Exit code {result.returncode}."
    counts = None
    if summarize is not None:
        try:
            counts = dict(sorted(Counter(summarize(json.loads(result.stdout))).items()))
        except (ValueError, KeyError, TypeError):
            if state == "passed":
                return Check(name, "failed", "Scanner did not supply a usable JSON result.", "error")
    return Check(name, state, detail, "" if state == "passed" else "error", counts)


def validate(cfg: dict, *, full: bool) -> list[dict]:
    checks = [Check("configuration", "passed", "Schema and cross-field validation passed.")]
    checks.append(execute("python tests", [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"]))
    checks.append(execute("workflow syntax", [sys.executable, "scripts/check_repository.py"]))
    if full:
        git = executable("git")
        git_bash = Path(git).parent.parent / "bin/bash.exe" if git and os.name == "nt" else None
        bash = str(git_bash) if git_bash and git_bash.is_file() else "bash"
        checks.extend([
            execute("python lint", ["ruff", "check", "devsecops", "scripts", "tests", "examples"]),
            execute("action syntax", ["actionlint", "-shellcheck=", "-pyflakes=", *[str(p) for p in sorted((ROOT / ".github/workflows").glob("*.yml"))]]),
            execute("Bash syntax", [bash, "-n", "scripts/install.sh"]),
            execute("Bash syntax", [bash, "-n", "scripts/validate.sh"]),
            execute("PowerShell syntax", ["pwsh", "-NoProfile", "-File", "scripts/check-powershell.ps1"]),
        ])
        with tempfile.TemporaryDirectory(prefix="platform-validation-") as temp:
            work = Path(temp)
            render(cfg, work / "rendered")
            env = terraform_environment(work)
            checks.append(execute("terraform format", ["terraform", "fmt", "-check", "-recursive", "terraform"], env=env))
            for stack in ("bootstrap", "workload"):
                directory = ROOT / "terraform" / stack
                tfenv = {**env, "TF_DATA_DIR": str(work / stack)}
                init = execute("terraform init", ["terraform", "init", "-backend=false", "-lockfile=readonly",
                                                  "-no-color"], cwd=directory, env=tfenv)
                selected = [init]
                if init.state == "passed":
                    selected += [
                        execute("terraform validate", ["terraform", "validate", "-no-color"],
                                cwd=directory, env=tfenv),
                        execute("terraform tests", ["terraform", "test", "-no-color"],
                                cwd=directory, env=tfenv),
                    ]
                checks.extend(Check(f"{stack}: {c.name}", c.state, c.detail, c.severity) for c in selected)
            if cfg["security"]["policy_as_code"]:
                checks.append(execute("policy tests", ["conftest", "verify", "--policy", "policies"]))
    return [asdict(check) for check in checks]


def checkov_command() -> list[str]:
    if os.name == "nt":
        python = ROOT / ".tools/python/checkov/Scripts/python.exe"
        if python.is_file():
            return [str(python), "-m", "checkov.main"]
    return ["checkov"]


def package_vulnerabilities(report: dict) -> list[str]:
    return ["unclassified" for dependency in report["dependencies"] for _ in dependency["vulns"]]


def trivy_findings(report: dict) -> list[str]:
    return [issue.get("Severity", "unclassified").lower()
            for result in report.get("Results", [])
            for section in ("Vulnerabilities", "Secrets", "Misconfigurations")
            for issue in result.get(section, [])]


def scan(cfg: dict, *, image: str = "", image_archive: Path | None = None, target: Path = ROOT) -> list[dict]:
    with tempfile.TemporaryDirectory(prefix="platform-scan-") as temp:
        isolated = terraform_environment(Path(temp))
        isolated.update(CHECKOV_SKIP_DOWNLOAD="true",
                        SEMGREP_SEND_METRICS="off",
                        SEMGREP_ENABLE_VERSION_CHECK="0",
                        TRIVY_CACHE_DIR=str(workspace_path(ROOT, ".platform/cache/trivy")))
        tasks = [
            ("SAST", ["semgrep", "scan", "--config", str(ROOT / "security/semgrep/rules.yml"),
                      "--metrics=off", "--disable-version-check", "--error", "--json",
                      "--exclude", ".tools", "--exclude", ".venv", "--exclude", ".terraform", "--exclude", ".platform", "."]),
            ("secret scanning", ["gitleaks", "dir", ".", "--redact", "--no-banner",
                                 "--config", str(ROOT / "security/gitleaks.toml")]),
        ]
        if target == ROOT or (target / "requirements.txt").is_file():
            tasks.append(("Python SCA", ["pip-audit", "-r", "requirements.txt", "--no-deps",
                                         "--disable-pip", "--strict", "--progress-spinner=off", "--format=json"]))
        else:
            tasks.append(("filesystem SCA", ["trivy", "fs", "--scanners", "vuln",
                                             "--severity", "HIGH,CRITICAL", "--exit-code", "1", "--format=json", "."]))
        if (target / "terraform").is_dir():
            tasks.extend([
                ("IaC scanner", [*checkov_command(), "-d", "terraform", "--framework", "terraform", "-o", "json"]),
                ("IaC lint", ["tflint", "--recursive", "--chdir=terraform", "--config=" + str(ROOT / "security/tflint.hcl")]),
            ])
        summaries = {
            "IaC scanner": lambda p: [str(item.get("severity") or "unclassified").lower()
                                     for item in p["results"]["failed_checks"]],
            "SAST": lambda p: [item["extra"]["severity"].lower() for item in p["results"]],
            "Python SCA": package_vulnerabilities,
            "filesystem SCA": trivy_findings,
        }
        checks = [execute(name, args, cwd=target, env=isolated, timeout=1200, summarize=summaries.get(name))
                  for name, args in tasks]
        dockerfile = target / "examples/sample-api/Dockerfile" if target == ROOT else target / "Dockerfile"
        if dockerfile.is_file():
            checks.append(execute("container configuration", ["trivy", "config", "--severity", "HIGH,CRITICAL",
                                                                 "--exit-code", "1", "--format=json",
                                                                 str(dockerfile.parent)],
                                  cwd=target, env=isolated, timeout=1200, summarize=trivy_findings))
        if cfg["security"]["policy_as_code"]:
            rendered = Path(temp) / "rendered"
            render(cfg, rendered)
            checks.append(execute("policy tests", ["conftest", "verify", "--policy", "policies"], env=isolated))
            checks.append(execute("configuration policy", ["conftest", "test", str(rendered / "platform.tfvars.json"),
                                                           "--policy", "policies"], env=isolated))
        if image or image_archive:
            source = ["--input", str(image_archive)] if image_archive else ["--image-src", "docker", image]
            for scanner, name in (("vuln", "container CVEs"), ("secret", "container secrets")):
                checks.append(execute(name, ["trivy", "image", "--scanners", scanner,
                                             "--severity", "HIGH,CRITICAL", "--exit-code", "1", "--format=json", *source],
                                      env=isolated, timeout=1200, summarize=trivy_findings))
        else:
            checks.append(Check("container scanning", "skipped", "Provide --image or --image-archive for image scanning."))
    return [asdict(check) for check in checks]


def preflight() -> list[dict]:
    policy = {
        "terraform": (["version", "-json"], ">=1.11,<2"),
        "docker": (["version", "--format", "{{.Server.Version}}"], "running Linux engine"),
        "aws": (["--version"], "CLI v2 for approved cloud operations"),
        "syft": (["version"], "release SBOM"),
        "cosign": (["version"], "keyless artifact verification"),
        "trivy": (["--version"], "vulnerability scanning"),
    }
    with tempfile.TemporaryDirectory(prefix="platform-preflight-") as temp:
        env = terraform_environment(Path(temp))
        checks = []
        for tool, (flags, requirement) in policy.items():
            try:
                result = run([tool, *flags], env=env, capture=True, timeout=15)
                output = result.stdout or result.stderr
                if tool == "terraform":
                    version = json.loads(output)["terraform_version"]
                    core = tuple(map(int, version.split("-")[0].split(".")))
                    if not (1, 11, 0) <= core < (2, 0, 0) or "-" in version:
                        raise PlatformError(f"Terraform {version} is outside the supported range.")
                if tool == "terraform":
                    output = "Terraform " + version
                elif tool in {"syft", "cosign"}:
                    output = next((line for line in output.splitlines() if line.startswith(("Version:", "GitVersion:"))),
                                  output)
                if tool == "aws" and not output.startswith("aws-cli/2."):
                    raise PlatformError("AWS CLI v2 is required.")
                checks.append(Check(tool, "passed", f"{requirement}. {output.strip().splitlines()[0][:120]}"))
            except (PlatformError, ValueError, KeyError, IndexError) as exc:
                checks.append(Check(tool, "skipped", str(exc)))
    return [asdict(check) for check in checks]
