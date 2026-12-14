"""Load the versioned configuration and render explicit operational inputs."""
from __future__ import annotations

import ipaddress
import json
import re
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

from .common import ROOT, PlatformError, json_bytes, write_atomic


class StrictLoader(yaml.SafeLoader):
    """YAML loader that rejects duplicate keys and aliases."""

    def compose_node(self, parent, index):
        if self.check_event(yaml.AliasEvent):
            raise PlatformError("YAML aliases are unsupported.")
        return super().compose_node(parent, index)


def _mapping(loader, node):
    result = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node)
        if not isinstance(key, str) or key in result:
            raise PlatformError("Configuration keys must be unique strings.")
        result[key] = loader.construct_object(value_node)
    return result


StrictLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _mapping)


def read_yaml(path: Path) -> dict:
    try:
        payload = path.read_bytes()
        if len(payload) > 128 * 1024:
            raise PlatformError("YAML input exceeds 128 KiB.")
        value = yaml.load(payload.decode("utf-8"), Loader=StrictLoader)
    except (OSError, UnicodeError, yaml.YAMLError, RecursionError):
        raise PlatformError(f"Could not read valid UTF-8 YAML from {path.name}.") from None
    if not isinstance(value, dict):
        raise PlatformError(f"{path.name} must contain a mapping.")
    return value


def merge(base: dict, overrides: dict) -> dict:
    result = {**base}
    for key, value in overrides.items():
        previous = result.get(key)
        result[key] = merge(previous, value) if isinstance(previous, dict) and isinstance(value, dict) else value
    return result


def load(path: Path) -> dict:
    raw = read_yaml(path)
    schema = json.loads((ROOT / "config/schema.json").read_text(encoding="utf-8"))
    selected = raw.get("platform", {})
    profile = selected.get("profile") if isinstance(selected, dict) else None
    if profile not in ("starter", "professional", "enterprise"):
        raise PlatformError("platform.profile must be starter, professional or enterprise.")
    base = read_yaml(ROOT / "config/platform.example.yaml")
    override = read_yaml(ROOT / f"profiles/{profile}.yaml")
    cfg = merge(merge(base, override), raw)
    error = next(Draft202012Validator(schema).iter_errors(cfg), None)
    if error:
        location = ".".join(map(str, error.absolute_path)) or "configuration"
        raise PlatformError(f"Invalid {location}: {error.validator} constraint failed.")
    check_dependencies(cfg)
    return cfg


def check_dependencies(cfg: dict) -> None:
    profile = cfg["platform"]["profile"]
    infra, aws, git = cfg["infrastructure"], cfg["aws"], cfg["github"]
    supply, deploy, integration = cfg["supply_chain"], cfg["deployment"], cfg["integration"]
    existing = integration["network"]
    if any(not cfg["security"][key] for key in (
        "sast", "sca", "iac_scanning", "secret_scanning", "container_scanning", "fail_on_high", "fail_on_critical"
    )):
        raise PlatformError("The required security gates must remain enabled.")
    if profile == "enterprise" and not cfg["security"]["policy_as_code"]:
        raise PlatformError("Enterprise requires policy as code.")
    if profile == "starter" and (
        any(infra[k] for k in ("create_vpc", "enable_ecr", "enable_ecs", "enable_load_balancer"))
        or deploy["enabled"] or any(supply.values())
    ):
        raise PlatformError("Starter supports local and CI validation. Choose Professional for cloud delivery.")
    if supply["verify_signatures"] and not supply["sign_artifacts"]:
        raise PlatformError("Signature verification requires artifact signing.")
    if supply["sign_artifacts"] and not supply["generate_sbom"]:
        raise PlatformError("Artifact signing requires SBOM generation.")
    if infra["enable_ecs"]:
        if not infra["enable_ecr"] or not cfg["monitoring"]["enabled"] or not integration["kms_key_arn"]:
            raise PlatformError("ECS requires ECR and KMS-encrypted CloudWatch logging.")
        if not re.fullmatch(r"sha256:[0-9a-f]{64}", infra["image_digest"]):
            raise PlatformError("ECS requires an existing ECR image digest.")
        if not infra["create_vpc"] and (not existing["vpc_id"] or not existing["private_subnet_ids"]):
            raise PlatformError("ECS requires a managed VPC or existing VPC and private subnets.")
        if not infra["create_vpc"] and not infra["confirm_existing_private_connectivity"]:
            raise PlatformError("Confirm DNS and ECR, CloudWatch Logs, and S3 connectivity for existing subnets.")
        if infra["create_vpc"] and not (infra["enable_nat_gateway"] or infra["enable_vpc_endpoints"]):
            raise PlatformError("Managed ECS networking requires NAT or private endpoints.")
    if infra["create_vpc"] and (existing["vpc_id"] or integration["mode"] in ("foundation", "existing-aws")):
        raise PlatformError("Managed VPC conflicts with externally managed infrastructure.")
    if infra["create_vpc"]:
        if not infra["flow_logs_bucket_arn"]:
            raise PlatformError("Managed VPC requires an approved S3 flow-log destination.")
        try:
            vpc = ipaddress.IPv4Network(infra["vpc_cidr"])
            if not 16 <= vpc.prefixlen <= 24 or not vpc.is_private:
                raise ValueError
        except ValueError:
            raise PlatformError("Managed VPC must have a private IPv4 CIDR between /16 and /24.") from None
    if (infra["enable_nat_gateway"] or infra["enable_vpc_endpoints"]) and not infra["create_vpc"]:
        raise PlatformError("Platform-managed NAT/endpoints require a platform-managed VPC.")
    if any(existing[k] for k in ("private_subnet_ids", "public_subnet_ids", "security_group_ids")) and not existing["vpc_id"]:
        raise PlatformError("External subnets and security groups require a VPC ID.")
    if infra["enable_managed_waf"] != infra["enable_load_balancer"]:
        raise PlatformError("The public ALB requires a separate explicit managed WAF opt-in.")
    if infra["enable_load_balancer"]:
        if not infra["alb_logs_bucket"] or not infra["alb_ingress_cidrs"]:
            raise PlatformError("ALB requires an approved access log bucket and explicit ingress CIDRs.")
        try:
            for cidr in infra["alb_ingress_cidrs"]:
                ipaddress.IPv4Network(cidr)
        except ValueError:
            raise PlatformError("ALB ingress CIDRs require valid IPv4 network addresses.") from None
        if not infra["waf_logs_arn"].startswith(f"arn:aws:logs:{aws['region']}:{aws['account_id']}:log-group:aws-waf-logs-"):
            raise PlatformError("WAF requires an approved regional CloudWatch log group.")
        if not infra["enable_ecs"] or (not infra["create_vpc"] and len(existing["public_subnet_ids"]) < 2):
            raise PlatformError("ALB requires ECS and at least two public subnets in distinct AZs.")
        prefix = f"arn:aws:acm:{aws['region']}:{aws['account_id']}:certificate/"
        if not infra["certificate_arn"].startswith(prefix):
            raise PlatformError("ALB requires an ACM certificate in the configured account and region.")
    if deploy["enabled"] != (cfg["platform"]["mode"] == "deployment"):
        raise PlatformError("Deployment mode and deployment.enabled must be explicitly enabled together.")
    if deploy["enabled"]:
        if not all((aws["account_id"], deploy["state_bucket"], git["organization"], git["repository"])):
            raise PlatformError("Deployment requires account, state bucket, and GitHub repository identity.")
        if not all(supply.values()):
            raise PlatformError("Deployment requires SBOM, signing and signature verification.")
        if git["organization"] == "customer-org" or git["repository"] == "customer-app":
            raise PlatformError("Set the actual GitHub organization and repository.")
    for key, service, scope in (
        ("kms_key_arn", "kms", f"{aws['region']}:{aws['account_id']}:key/"),
        ("cloudtrail_arn", "cloudtrail", f"{aws['region']}:{aws['account_id']}:trail/"),
    ):
        value = integration[key]
        if value and aws["account_id"] and not value.startswith(f"arn:aws:{service}:{scope}"):
            raise PlatformError(f"integration.{key} must belong to the configured account and region.")


def render(cfg: dict, target: Path) -> None:
    git, aws, infra = cfg["github"], cfg["aws"], cfg["infrastructure"]
    name = f"{cfg['platform']['name']}-{aws['environment']}"
    values = {
        "name": name, "region": aws["region"], "account_id": aws["account_id"] or "111122223333",
        "enable_ecr": infra["enable_ecr"], "enable_ecs": infra["enable_ecs"],
        "create_vpc": infra["create_vpc"], "enable_nat_gateway": infra["enable_nat_gateway"],
        "enable_vpc_endpoints": infra["enable_vpc_endpoints"], "vpc_cidr": infra["vpc_cidr"],
        "enable_load_balancer": infra["enable_load_balancer"], "certificate_arn": infra["certificate_arn"],
        "alb_ingress_cidrs": infra["alb_ingress_cidrs"], "alb_logs_bucket": infra["alb_logs_bucket"],
        "flow_logs_bucket_arn": infra["flow_logs_bucket_arn"], "enable_managed_waf": infra["enable_managed_waf"],
        "waf_logs_arn": infra["waf_logs_arn"],
        "image_digest": infra["image_digest"],
        "log_retention_days": cfg["monitoring"]["log_retention_days"], **cfg["integration"]["network"],
        "kms_key_arn": cfg["integration"]["kms_key_arn"], "cloudtrail_arn": cfg["integration"]["cloudtrail_arn"],
        "tags": {"Project": "AWSDevSecOpsPlatform", "Environment": aws["environment"],
                 "ManagedBy": "Terraform", "Profile": cfg["platform"]["profile"]},
    }
    write_atomic(target / "platform.tfvars.json", json_bytes(values))
    write_atomic(target / "ci.json", json_bytes({
        "repository": f"{git['organization']}/{git['repository']}", "branch": git["branch"],
        "security": cfg["security"], "supply_chain": cfg["supply_chain"],
    }))
