"""Safety, compatibility, reproducibility and application regressions."""
import io
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from contextlib import redirect_stderr, redirect_stdout
from hashlib import sha256
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import urlopen

from devsecops.cli import main
from devsecops.common import ROOT, PlatformError, terraform_environment
from devsecops.configuration import load, render
from devsecops.packaging import considered, package, verify


class ProjectTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.path = Path(temporary.name)
        self.config = self.path / "platform.yaml"

    def write(self, data):
        self.config.write_text(data, encoding="utf-8")
        return self.config

    def test_profiles_and_deterministic_render(self):
        for profile in ("starter", "professional", "enterprise"):
            with self.subTest(profile=profile):
                cfg = load(self.write(f"platform:\n  profile: {profile}\n"))
                self.assertFalse(cfg["infrastructure"]["enable_ecs"])
                self.assertFalse(cfg["infrastructure"]["enable_ecr"])
                for directory in ("one", "two"):
                    render(cfg, self.path / directory)
                for name in ("platform.tfvars.json", "ci.json"):
                    self.assertEqual((self.path / "one" / name).read_bytes(),
                                     (self.path / "two" / name).read_bytes())

    def test_invalid_configs(self):
        profiles = [
            "platform: {profile: fictional}",
            "platform: {profile: professional, profile: starter}",
            "platform: {profile: starter}\ninfrastructure: {enable_ecr: true}",
            "platform: {profile: professional}\ninfrastructure: {enable_ecs: true}",
            "platform: {profile: enterprise}\nsecurity: {policy_as_code: false}",
            "platform: {profile: professional, mode: deployment}",
            "platform: {profile: professional}\ndeployment: {automatic_apply: true}",
            "platform: {profile: professional}\nsecurity: {sast: false}",
        ]
        for value in profiles:
            with self.subTest(config=value), self.assertRaises(PlatformError):
                load(self.write(value))

    def test_cloud_commands_blocked_before_process(self):
        self.write("platform: {profile: professional}")
        commands = {"plan": [], "status": [], "deploy": [],
                    "rollback": ["--task-definition", "placeholder"],
                    "publish": ["--image", "some-image", "--source-commit", "invalid"]}
        for command, flags in commands.items():
            with self.subTest(command=command), patch("devsecops.deployment.run") as process:
                stderr = io.StringIO()
                with redirect_stderr(stderr):
                    self.assertEqual(main([command, "--config", str(self.config), "--json-log", *flags]), 2)
                self.assertIn("blocked in Development Mode", stderr.getvalue())
                process.assert_not_called()

    def test_plan_replacement_and_changed_digest_are_rejected(self):
        from devsecops.deployment import Cloud

        cloud = Cloud.__new__(Cloud)
        cloud.terraform = lambda *_: '{"resource_changes":[{"type":"aws_ecr_repository","change":{"actions":["delete","create"]}}]}'
        with self.assertRaisesRegex(PlatformError, "deletion or replacement"):
            cloud.plan_summary(self.path / "workload.tfplan")

        (self.path / "workload.tfplan").write_bytes(b"test plan")
        (self.path / "review.json").write_bytes(b'{"plan_sha256":"wrong"}')
        with patch.object(cloud, "init") as init, self.assertRaisesRegex(PlatformError, "Approval digest"):
            cloud.deploy(self.path, "incorrect")
        init.assert_not_called()

    def test_no_destroy_entrypoint(self):
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as stopped:
            main(["destroy"])
        self.assertEqual(stopped.exception.code, 2)

    def test_local_terraform_env_filters_credentials(self):
        fake = {key: "dummy" for key in ("AWS_ACCESS_KEY_ID", "AWS_PROFILE", "AWS_WEB_IDENTITY_TOKEN_FILE",
                                         "TF_CLI_ARGS", "GITHUB_TOKEN")}
        with patch.dict(os.environ, fake):
            environment = terraform_environment(self.path)
            for key in fake:
                self.assertNotIn(key, environment)
        self.assertEqual(environment["AWS_EC2_METADATA_DISABLED"], "true")
        self.assertEqual(Path(environment["AWS_CONFIG_FILE"]).read_bytes(), b"")

    def test_install_dry_run_and_integration_conflicts(self):
        target = self.path / "app"
        (target / ".git").mkdir(parents=True)
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(main(["install", "--dry-run"]), 0)
            self.assertEqual(main(["install", "--into", str(target), "--dry-run"]), 0)
            self.assertFalse((target / ".github").exists())
            self.assertEqual(main(["install", "--into", str(target)]), 0)
            self.assertEqual(main(["install", "--into", str(target)]), 0)
            workflow = target / ".github/workflows/platform-quality.yml"
            workflow.write_text("user edits", encoding="utf-8")
            self.assertEqual(main(["install", "--into", str(target), "--json-log"]), 2)
            self.assertEqual(workflow.read_text(encoding="utf-8"), "user edits")

    def test_installer_missing_dependency(self):
        from devsecops.common import run
        with self.assertRaisesRegex(PlatformError, "Required executable"):
            run(["missing-platform-tool17834"])

    def test_dynamic_configuration_immutable(self):
        self.write("platform: {profile: professional}\n")
        old = self.config.read_bytes()
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(main(["configure", "--config", str(self.config), "--dry-run"]), 0)
            self.assertEqual(main(["configure", "--config", str(self.config), "--profile", "starter", "--json-log"]), 2)
        self.assertEqual(self.config.read_bytes(), old)

    def test_distribution_digest_precedes_extraction(self):
        archive = package(self.path / "release")
        destination = self.path / "unpacked"
        for wrong in ("0" * 64, "", "invalid"):
            with self.assertRaisesRegex(PlatformError, "SHA-256"):
                verify(archive, expected_sha256=wrong, extract_to=destination)
            self.assertFalse(destination.exists())
        digest = sha256(archive.read_bytes()).hexdigest()
        verify(archive, expected_sha256=digest.upper(), extract_to=destination)
        self.assertTrue((destination / "README.md").is_file())

    def test_distribution(self):
        first = package(self.path / "one")
        second = package(self.path / "two")
        self.assertEqual(sha256(first.read_bytes()).digest(), sha256(second.read_bytes()).digest())
        for excluded in ("config/platform.yaml", "config/private.pem", "terraform/workload/workload.tfplan",
                         "terraform/workload/.terraform/config.json", "terraform/workload/my.tfstate.backup",
                         ".env", "dist/abc.txt", ".git/config"):
            self.assertFalse(considered(Path(excluded)), excluded)
        directory = self.path / "extracted"
        verify(first, extract_to=directory)
        for name in ("COMMERCIAL-BRIEF.md", "COMMERCIAL-BRIEF.es.md"):
            self.assertEqual((directory / name).read_bytes(), (ROOT / name).read_bytes())
        for workflow in (directory / ".github/workflows").glob("*.yml"):
            for line in workflow.read_text(encoding="utf-8").splitlines():
                if "pip install --require-hashes -r " in line:
                    lockfile = line.split(" -r ", 1)[1].split()[0]
                    self.assertTrue((directory / lockfile).is_file(), f"{workflow.name}: {lockfile}")
        proc = subprocess.run([sys.executable, "-m", "devsecops", "version"], cwd=directory,
                              check=True, capture_output=True, text=True)
        self.assertEqual(proc.stdout.strip(), "1.0.0")
        self.assertTrue((directory / "config/schema.json").is_file())
        self.assertTrue((directory / "terraform/workload/.terraform.lock.hcl").is_file())


class ApplicationTests(unittest.TestCase):
    def test_reference_http(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("sample_api", ROOT / "examples/sample-api/src/app.py")
        app = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(app)
        with ThreadingHTTPServer(("127.0.0.1", 0), app.Handler) as server:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                base = f"http://127.0.0.1:{server.server_port}"
                self.assertEqual(urlopen(base + "/health", timeout=3).status, 200)
                with self.assertRaises(HTTPError) as failure:
                    urlopen(base + "/unknown", timeout=3)
                self.assertEqual(failure.exception.code, 404)
            finally:
                server.shutdown()
                thread.join()


if __name__ == "__main__":
    unittest.main()
