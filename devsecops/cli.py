"""The platform's cross-platform command line."""
from __future__ import annotations

import argparse
import json
import logging
import sys
import tempfile
from pathlib import Path

from . import __version__
from .common import ROOT, PlatformError, json_bytes, workspace_path, write_atomic

COMMANDS = {
    "install": "Install hash-locked Python dependencies or integrate into a Git worktree",
    "configure": "Initialize, validate and render the central YAML configuration",
    "preflight": "Inspect local dependencies and compatibility",
    "validate": "Run configuration and local tests",
    "scan": "Execute the required security gates",
    "plan": "Create a future AWS workload plan for review",
    "deploy": "Apply an explicitly approved saved plan",
    "status": "Verify the configured workload in an authorized AWS session",
    "rollback": "Restore an approved signed ECS application revision",
    "publish": "Scan, publish and sign an approved image in ECR",
    "report": "Consolidate the recorded validation results",
    "package": "Build or verify a deterministic distribution ZIP",
    "version": "Print the platform version",
}
CLOUD = {"plan", "deploy", "status", "rollback", "publish"}


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(prog="python -m devsecops", description="AWS DevSecOps Platform")
    commands = root.add_subparsers(dest="command", required=True)
    for name, description in COMMANDS.items():
        cmd = commands.add_parser(name, help=description, description=description)
        cmd.add_argument("--json-log", action="store_true", help="Emit JSON diagnostics to stderr.")
        if name not in {"install", "version", "package", "preflight"}:
            cmd.add_argument("--config", type=Path, default=ROOT / "config/platform.yaml")
        if name in CLOUD:
            cmd.add_argument("--confirm-account")
        if name in {"plan", "deploy"}:
            cmd.add_argument("--plan-directory", type=Path, default=ROOT / ".platform/plan")
        if name == "deploy":
            cmd.add_argument("--approve-plan")
        if name == "rollback":
            cmd.add_argument("--task-definition", required=True)
            cmd.add_argument("--approve-rollback", action="store_true")
        if name in {"scan", "publish"}:
            cmd.add_argument("--image", required=name == "publish", default="")
        if name == "publish":
            cmd.add_argument("--source-commit", required=True)
        if name == "scan":
            cmd.add_argument("--target", type=Path, default=ROOT)
            cmd.add_argument("--image-archive", type=Path, help="Scan a locally saved Docker image archive.")
        if name == "install":
            cmd.add_argument("--dry-run", action="store_true")
            cmd.add_argument("--into", type=Path, help="Existing Git worktree to integrate.")
            cmd.add_argument("--component", choices=("validation", "quality"),
                             help="Choose a validation-only or full quality workflow with --into.")
        if name == "configure":
            cmd.add_argument("--profile", choices=("starter", "professional", "enterprise"))
            cmd.add_argument("--interactive", action="store_true")
            cmd.add_argument("--dry-run", action="store_true")
        if name == "validate":
            cmd.add_argument("--full", action="store_true")
        if name in {"validate", "scan", "preflight"}:
            cmd.add_argument("--strict", action="store_true", help="Treat skipped checks as failures.")
        if name == "package":
            cmd.add_argument("--output", type=Path, default=ROOT / "dist")
            cmd.add_argument("--sbom", type=Path)
            cmd.add_argument("--verify", type=Path)
            cmd.add_argument("--expected-sha256", help="Check against an independently obtained ZIP digest.")
            cmd.add_argument("--extract", type=Path)
    return root


def configuration(args):
    from .configuration import load, render
    config = args.config
    if not config.exists() and args.command != "configure":
        if config != ROOT / "config/platform.yaml":
            raise PlatformError("The selected configuration file does not exist.")
        config = ROOT / "config/platform.example.yaml"
    if args.command == "configure":
        if args.interactive and args.profile:
            raise PlatformError("Use either --interactive or --profile.")
        profile = args.profile
        if args.interactive:
            if not sys.stdin.isatty():
                raise PlatformError("--interactive requires a terminal.")
            profile = input("Commercial profile [professional]: ").strip() or "professional"
        if profile and profile not in ("starter", "professional", "enterprise"):
            raise PlatformError("Unknown commercial profile.")
        if config.exists() and profile:
            raise PlatformError("Choose the profile in the existing YAML; configure preserves that file.")
        if not config.exists():
            with tempfile.TemporaryDirectory() as work:
                seed = Path(work) / "candidate.yaml"
                seed.write_text("platform:\n  profile: " + (profile or "professional") + "\n", encoding="utf-8")
                cfg = load(seed)
                if not args.dry_run:
                    config.parent.mkdir(parents=True, exist_ok=True)
                    try:
                        with config.open("xb") as stream:
                            stream.write(seed.read_bytes())
                    except FileExistsError:
                        raise PlatformError("Configuration was created concurrently; retry.") from None
        else:
            cfg = load(config)
        if not args.dry_run:
            render(cfg, workspace_path(ROOT, ".platform/generated"))
        print(f"Configuration valid for {cfg['platform']['profile']} ({cfg['platform']['mode']}).")
        return None
    return load(config)


def has_errors(rows: list[dict], strict: bool) -> int:
    return int(any(row["state"] == "failed" or (strict and row["state"] == "skipped") for row in rows))


def operate(args) -> int:
    if args.command == "version":
        print(__version__)
        return 0
    if args.command == "install":
        from .installer import install, integrate
        if args.into:
            integrate(args.into, dry_run=args.dry_run, component=args.component or "quality")
        else:
            if args.component:
                raise PlatformError("--component requires --into.")
            install(dry_run=args.dry_run)
        return 0
    if args.command == "package":
        from .packaging import package, verify
        if args.extract and not args.verify:
            raise PlatformError("--extract requires --verify.")
        if args.expected_sha256 is not None and not args.verify:
            raise PlatformError("--expected-sha256 requires --verify.")
        if args.verify:
            verify(args.verify, extract_to=args.extract, expected_sha256=args.expected_sha256)
            print("Package integrity verified.")
        else:
            print(package(args.output, sbom=args.sbom))
        return 0

    from .validation import preflight, scan, validate
    if args.command == "preflight":
        rows = preflight()
        print(json_bytes(rows).decode(), end="")
        return has_errors(rows, args.strict)
    cfg = configuration(args)
    if args.command == "configure":
        return 0
    if args.command in CLOUD:
        from .deployment import dispatch
        result = dispatch(cfg, args)
        if result is not None:
            print(json_bytes(result).decode(), end="")
        return 0

    from .reporting import report
    directory = workspace_path(ROOT, ".platform/reports")
    if args.command == "report":
        rows = [row for name in ("validate", "scan") if (directory / f"{name}.json").is_file()
                for row in json.loads((directory / f"{name}.json").read_bytes())]
        if not rows:
            raise PlatformError("Run validate or scan before generating reports.")
        report(rows, directory, html=cfg["reporting"]["html"], exception_path=ROOT / "security/exceptions.json")
        print(directory / "report.json")
        return 0
    if args.command == "scan":
        if not args.target.resolve().is_dir() or args.image.startswith("-"):
            raise PlatformError("Choose a valid target directory and local Docker image.")
        if args.image_archive and (args.image or not args.image_archive.resolve().is_file()):
            raise PlatformError("--image-archive needs an existing file and cannot be combined with --image.")
        rows = scan(cfg, image=args.image,
                    image_archive=args.image_archive.resolve() if args.image_archive else None,
                    target=args.target.resolve())
    else:
        rows = validate(cfg, full=args.full)
    write_atomic(directory / f"{args.command}.json", json_bytes(rows))
    print(json_bytes(rows).decode(), end="")
    return has_errors(rows, args.strict)


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        return operate(args)
    except (PlatformError, OSError, ValueError, KeyError) as exc:
        if args.json_log:
            print(json.dumps({"level": "error", "command": args.command, "message": str(exc)}), file=sys.stderr)
        else:
            logging.getLogger(__name__).error("%s", exc)
        return 2
    except KeyboardInterrupt:
        return 130
