"""Operator-gated planning, reviewed deployment, publishing and application recovery."""
from __future__ import annotations

import json
import os
import re
import tempfile
from base64 import b64encode
from collections import Counter
from hashlib import sha256
from pathlib import Path

from .common import ROOT, PlatformError, json_bytes, run, terraform_environment, write_atomic
from .configuration import render

WORKLOAD = ROOT / "terraform" / "workload"


def gate(cfg: dict, account_confirmation: str | None) -> None:
    if cfg["platform"]["mode"] != "deployment" or not cfg["deployment"]["enabled"]:
        raise PlatformError("Cloud commands are blocked in Development Mode.")
    if account_confirmation != cfg["aws"]["account_id"]:
        raise PlatformError("Confirm the configured AWS account explicitly with --confirm-account.")
    if not all(os.environ.get(key) for key in ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "AWS_SESSION_TOKEN")):
        raise PlatformError("Export an authorized temporary AWS session. Permanent keys and inherited profiles are blocked.")


class Cloud:
    def __init__(self, cfg: dict, directory: Path):
        self.cfg = cfg
        self.directory = directory
        self.account = cfg["aws"]["account_id"]
        self.region = cfg["aws"]["region"]
        self.name = f"{cfg['platform']['name']}-{cfg['aws']['environment']}"
        self.repo_url = f"{self.account}.dkr.ecr.{self.region}.amazonaws.com/{self.name}"
        self.env = terraform_environment(directory, cloud=True)
        self.env.update(TF_DATA_DIR=str(directory / "terraform"), AWS_REGION=self.region,
                        AWS_DEFAULT_REGION=self.region)
        identity = self.aws("sts", "get-caller-identity")
        if identity["Account"] != self.account or ":assumed-role/" not in identity["Arn"]:
            raise PlatformError("Expected an assumed role session in the configured AWS account.")
        self.tf_args = ["terraform", f"-chdir={WORKLOAD}"]

    def aws(self, *arguments: str) -> dict:
        result = run(["aws", "--region", self.region, "--output", "json", *arguments],
                     env=self.env, capture=True, timeout=900)
        return json.loads(result.stdout) if result.stdout.strip() else {}

    def terraform(self, *arguments: str, allowed=(0,)) -> str:
        return run([*self.tf_args, *arguments], env=self.env, capture=True,
                   timeout=3600, allowed=allowed).stdout

    def init(self) -> None:
        self.terraform("init", "-input=false", "-lockfile=readonly", "-no-color",
                       f"-backend-config=bucket={self.cfg['deployment']['state_bucket']}",
                       f"-backend-config=key={self.name}/terraform.tfstate",
                       f"-backend-config=region={self.region}", "-backend-config=use_lockfile=true",
                       "-backend-config=encrypt=true")

    def plan_summary(self, path: Path) -> dict:
        plan = json.loads(self.terraform("show", "-json", str(path)))
        changes = Counter()
        for item in plan.get("resource_changes", []):
            actions = item["change"]["actions"]
            if "delete" in actions:
                raise PlatformError("Plan contains deletion or replacement. Use the reviewed infrastructure recovery procedure.")
            if actions != ["no-op"]:
                changes[f"{item['type']}: {'+'.join(actions)}"] += 1
        return dict(sorted(changes.items()))

    def registry_environment(self) -> dict:
        password = run(["aws", "--region", self.region, "ecr", "get-login-password"],
                       env=self.env, capture=True).stdout.strip()
        if not password:
            raise PlatformError("ECR did not return a registry authorization token.")
        registry = self.repo_url.split("/")[0]
        auth = b64encode(("AWS:" + password).encode()).decode()
        location = self.directory / "docker"
        write_atomic(location / "config.json", json_bytes({"auths": {registry: {"auth": auth}}}))
        return {**self.env, "DOCKER_CONFIG": str(location)}

    def publish(self, local_image: str, source_commit: str) -> None:
        if not self.cfg["infrastructure"]["enable_ecr"]:
            raise PlatformError("Enable and apply the ECR workload before publishing.")
        if not re.fullmatch(r"[0-9a-f]{40}", source_commit):
            raise PlatformError("Provide the 40-character source commit for image tagging.")
        from .validation import scan
        if any(row["state"] != "passed" for row in scan(self.cfg, image=local_image)):
            raise PlatformError("All local quality gates must pass before publication.")
        tag = f"sha-{source_commit}"
        staged = f"{self.repo_url}:{tag}"
        identity_env = {key: os.environ[key] for key in
                        ("ACTIONS_ID_TOKEN_REQUEST_URL", "ACTIONS_ID_TOKEN_REQUEST_TOKEN") if os.environ.get(key)}
        git = self.cfg["github"]
        repo = f"{git['organization']}/{git['repository']}"
        workflow = f"{repo}/.github/workflows/supply-chain.yml@refs/heads/{git['branch']}"
        if (len(identity_env) != 2 or local_image.startswith("-") or
                os.environ.get("GITHUB_WORKFLOW_REF") != workflow or os.environ.get("GITHUB_SHA") != source_commit or
                not (os.environ.get("GITHUB_RUN_ID", "").isdigit() and os.environ.get("GITHUB_RUN_ATTEMPT", "").isdigit())):
            raise PlatformError("Publication requires the authorized GitHub OIDC workflow and a local image.")
        cli_env = {**self.registry_environment(), **identity_env}
        run(["docker", "tag", local_image, staged], env=cli_env, capture=True)
        push = run(["docker", "push", staged], env=cli_env, capture=True, timeout=1200, allowed=(0, 1))
        found = self.aws("ecr", "batch-get-image", "--repository-name", self.name,
                         "--image-ids", f"imageTag={tag}", "--accepted-media-types",
                         "application/vnd.docker.distribution.manifest.v2+json",
                         "application/vnd.oci.image.manifest.v1+json").get("images", [])
        if len(found) != 1:
            raise PlatformError(f"Could not resolve the pushed image (Docker exit code {push.returncode}).")
        remote = found[0]
        image_config = json.loads(remote["imageManifest"])["config"]["digest"]
        local_id = run(["docker", "image", "inspect", "--format", "{{.Id}}", local_image],
                       env=cli_env, capture=True).stdout.strip()
        if image_config != local_id:
            raise PlatformError("Immutable ECR tag contains a different image configuration digest.")
        digest = remote["imageId"]["imageDigest"]
        if not re.fullmatch(r"sha256:[0-9a-f]{64}", digest):
            raise PlatformError("ECR did not return a valid digest.")
        reference = f"{self.repo_url}@{digest}"
        sbom = self.directory / "image.spdx.json"
        run(["syft", f"docker:{staged}", "-o", f"spdx-json={sbom}"], env=cli_env, capture=True, timeout=900)
        run(["cosign", "sign", "--yes", reference], env=cli_env, capture=True, timeout=300)
        run(["cosign", "attest", "--yes", "--type", "spdxjson", "--predicate", str(sbom), reference],
            env=cli_env, capture=True, timeout=300)
        provenance = self.directory / "provenance.json"
        base = json.loads((ROOT / "versions.lock").read_bytes())["docker_base"]
        invocation = f"https://github.com/{repo}/actions/runs/{os.environ['GITHUB_RUN_ID']}/attempts/{os.environ['GITHUB_RUN_ATTEMPT']}"
        write_atomic(provenance, json_bytes({
            "buildDefinition": {
                "buildType": "https://docs.docker.com/reference/cli/docker/buildx/build/",
                "externalParameters": {"source": f"https://github.com/{repo}", "commit": source_commit,
                                       "context": "examples/sample-api", "platform": "linux/amd64"},
                "internalParameters": {"workflow": workflow},
                "resolvedDependencies": [
                    {"uri": f"git+https://github.com/{repo}", "digest": {"gitCommit": source_commit}},
                    {"uri": f"pkg:docker/{base['repository']}@{base['tag']}", "digest": {"sha256": base["digest"].split(":")[1]}},
                ],
            },
            "runDetails": {"builder": {"id": f"https://github.com/{workflow}"},
                           "metadata": {"invocationId": invocation}},
        }))
        run(["cosign", "attest", "--yes", "--type", "slsaprovenance1", "--predicate", str(provenance), reference],
            env=cli_env, capture=True, timeout=300)
        self.verify_image(reference, env=cli_env)
        print(reference)

    def verify_image(self, image: str, *, env: dict | None = None) -> None:
        digest = image.rsplit("@", 1)[-1]
        if image != f"{self.repo_url}@{digest}" or not re.fullmatch(r"sha256:[0-9a-f]{64}", digest):
            raise PlatformError("Image must use a verified digest in the configured ECR repository.")
        details = self.aws("ecr", "describe-images", "--repository-name", self.name,
                           "--image-ids", f"imageDigest={digest}")
        if not any(item["imageDigest"] == digest for item in details["imageDetails"]):
            raise PlatformError("Image digest is not present in the configured repository.")
        git = self.cfg["github"]
        identity = (f"https://github.com/{git['organization']}/{git['repository']}"
                    f"/.github/workflows/supply-chain.yml@refs/heads/{git['branch']}")
        base = ["--certificate-identity", identity, "--certificate-oidc-issuer",
                "https://token.actions.githubusercontent.com"]
        if env is None:
            env = self.registry_environment()
        for command, flags in (
            ("verify", []),
            ("verify-attestation", ["--type", "spdxjson"]),
            ("verify-attestation", ["--type", "slsaprovenance1"]),
        ):
            run(["cosign", command, *base, *flags, image], env=env, capture=True, timeout=300)

    def ensure_ecs_stable(self, expected: str | None = None) -> dict:
        self.aws("ecs", "wait", "services-stable", "--cluster", self.name, "--services", self.name)
        status = self.aws("ecs", "describe-services", "--cluster", self.name, "--services", self.name)
        if status.get("failures") or len(status.get("services", [])) != 1:
            raise PlatformError("The configured ECS service could not be verified.")
        service = status["services"][0]
        primary = [item for item in service.get("deployments", []) if item["status"] == "PRIMARY"]
        if len(primary) != 1 or primary[0].get("rolloutState") != "COMPLETED":
            raise PlatformError("ECS deployment is not completed.")
        task_arn = service["taskDefinition"]
        definition = self.aws("ecs", "describe-task-definition", "--task-definition", task_arn)["taskDefinition"]
        image = next(item["image"] for item in definition["containerDefinitions"] if item["name"] == "app")
        if expected and image != expected:
            raise PlatformError("ECS stabilized on a different image. Review circuit breaker events.")
        return {"cluster": self.name, "service": self.name, "task_definition": task_arn, "image": image}

    def plan(self, directory: Path) -> dict:
        directory.mkdir(parents=True, exist_ok=True)
        path = directory / "workload.tfplan"
        if path.exists() or (directory / "review.json").exists():
            raise PlatformError("Use a new plan directory for each review.")
        trail = self.cfg["integration"]["cloudtrail_arn"]
        if trail and not self.aws("cloudtrail", "get-trail-status", "--name", trail).get("IsLogging"):
            raise PlatformError("The configured external CloudTrail trail is not logging.")
        self.init()
        render(self.cfg, self.directory)
        if self.cfg["security"]["policy_as_code"]:
            run(["conftest", "test", str(self.directory / "platform.tfvars.json"), "--policy", str(ROOT / "policies")],
                env=self.env, capture=True)
        self.terraform("plan", "-input=false", "-no-color", "-lock-timeout=2m", "-detailed-exitcode",
                       f"-var-file={self.directory / 'platform.tfvars.json'}", f"-out={path}", allowed=(0, 2))
        review = {"account": self.account, "region": self.region, "workload": self.name,
                  "configuration_sha256": sha256(json_bytes(self.cfg)).hexdigest(),
                  "plan_sha256": sha256(path.read_bytes()).hexdigest(), "changes": self.plan_summary(path)}
        write_atomic(directory / "review.json", json_bytes(review))
        return review

    def deploy(self, directory: Path, approved: str) -> dict:
        path = directory / "workload.tfplan"
        review = json.loads((directory / "review.json").read_bytes())
        digest = sha256(path.read_bytes()).hexdigest()
        if (approved != digest or review["plan_sha256"] != digest or review["workload"] != self.name or
                review["account"] != self.account or review["region"] != self.region or
                review["configuration_sha256"] != sha256(json_bytes(self.cfg)).hexdigest()):
            raise PlatformError("Approval digest, account, region or reviewed configuration does not match.")
        self.init()
        if self.plan_summary(path) != review["changes"]:
            raise PlatformError("Reviewed change summary does not match the saved plan.")
        ecs = self.cfg["infrastructure"]["enable_ecs"]
        image = f"{self.repo_url}@{self.cfg['infrastructure']['image_digest']}"
        if ecs:
            self.verify_image(image)
        self.terraform("apply", "-input=false", "-no-color", "-lock-timeout=2m", str(path))
        return self.ensure_ecs_stable(image) if ecs else {"workload": self.name, "status": "applied"}

    def rollback(self, task_definition: str) -> dict:
        if not self.cfg["infrastructure"]["enable_ecs"]:
            raise PlatformError("The ECS runtime is disabled.")
        pattern = rf"arn:aws:ecs:{re.escape(self.region)}:{self.account}:task-definition/{re.escape(self.name)}:[1-9][0-9]*"
        if not re.fullmatch(pattern, task_definition):
            raise PlatformError("Rollback requires a task revision ARN from the configured family.")
        definition = self.aws("ecs", "describe-task-definition", "--task-definition", task_definition)["taskDefinition"]
        image = next(item["image"] for item in definition["containerDefinitions"] if item["name"] == "app")
        self.verify_image(image)
        self.aws("ecs", "update-service", "--cluster", self.name, "--service", self.name,
                 "--task-definition", task_definition)
        return self.ensure_ecs_stable(image)


def dispatch(cfg: dict, args) -> dict | None:
    gate(cfg, args.confirm_account)
    if args.command == "deploy" and not re.fullmatch(r"[0-9a-f]{64}", args.approve_plan or ""):
        raise PlatformError("Apply requires the reviewed --approve-plan SHA-256.")
    if args.command == "rollback" and not args.approve_rollback:
        raise PlatformError("Rollback requires explicit --approve-rollback.")
    with tempfile.TemporaryDirectory(prefix="platform-cloud-") as temporary:
        cloud = Cloud(cfg, Path(temporary))
        if args.command == "plan":
            return cloud.plan(args.plan_directory.resolve())
        if args.command == "deploy":
            return cloud.deploy(args.plan_directory.resolve(), args.approve_plan)
        if args.command == "publish":
            cloud.publish(args.image, args.source_commit)
            return None
        if args.command == "rollback":
            return cloud.rollback(args.task_definition)
        if cfg["infrastructure"]["enable_ecs"]:
            return cloud.ensure_ecs_stable(f"{cloud.repo_url}@{cfg['infrastructure']['image_digest']}")
        if cfg["infrastructure"]["enable_ecr"]:
            cloud.aws("ecr", "describe-repositories", "--repository-names", cloud.name)
            return {"repository": cloud.repo_url, "status": "present"}
        return {"account": cloud.account, "region": cloud.region, "runtime": "disabled"}
