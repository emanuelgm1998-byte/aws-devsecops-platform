# Configuration contract

The [example YAML](../config/platform.example.yaml) and [schema](../config/schema.json) establish the contract. The loader applies common defaults, then the selected commercial profile and finally the user's YAML. YAML anchors, aliases, duplicate keys and unknown properties fail validation. Effective values and CI settings render to deterministic JSON in `.platform/generated/`. Keep customer YAML and generated values out of the ZIP.

| Section | Controls |
|---|---|
| `platform` | Name, version, profile and operating mode |
| `aws`, `github` | Account/region/environment and trusted workflow repository/branch |
| `integration` | Integration mode and existing resource references |
| `infrastructure` | Optional ECR, ECS, VPC, NAT, endpoints and TLS ingress |
| `security`, `supply_chain` | Mandatory checks; Enterprise OPA; signing prerequisites |
| `deployment` | Explicit opt-in, state bucket and required approval |
| `monitoring`, `reporting` | CloudWatch retention and HTML report selection |

The state key is derived from the platform name and environment. Use explicit names per account and environment. GitHub configuration must match the deployment branch and repository at runtime. Default cloud component flags are false. ECS requires ECR, CloudWatch, a real digest, a CloudWatch-compatible customer KMS key, and private network access to ECR, S3 and CloudWatch Logs. A managed VPC also requires the S3 Flow Logs destination. TLS load balancing additionally requires an ACM certificate, HTTPS source CIDRs two public subnets in distinct Availability Zones, an approved S3 access logging destination and a separate opt-in for managed AWS WAF and an approved CloudWatch WAF log group.

## Existing AWS and foundation contract

Read external values from the owning team's approved outputs or documentation. The consuming project accepts IDs and ARNs through YAML. It does not read a different Terraform state automatically.

| External value | Destination |
|---|---|
| VPC ID | `integration.network.vpc_id` |
| Private subnet IDs | `integration.network.private_subnet_ids` |
| Public subnet IDs for ALB | `integration.network.public_subnet_ids` |
| Additional security group IDs | `integration.network.security_group_ids` |
| Applicable KMS key ARN | `integration.kms_key_arn` |
| Existing trail ARN | `integration.cloudtrail_arn` |
| Log retention expectation | `monitoring.log_retention_days` |

Use `integration.mode: existing-aws` or `integration.mode: foundation`. Leave `create_vpc` false and affirm `confirm_existing_private_connectivity` only after proving private access. Independent subnets, existing security groups, KMS and CloudTrail resources are externally owned. The platform still creates the task security group, registry, runtime and application log group if activated. KMS support assumes you've authorized the specific services and roles in the key policy. Existing trails are queried in authorized planning to confirm logging status.

## Existing repository

Run `python -m devsecops install --into PATH --dry-run`. The installer shows files proposed for a Python/Docker worktree and refuses conflicts. Choose `--component validation` for Python validation only or `--component quality` for the full quality workflow and its vendored scanner support. Review the initial integration diff before committing. Configure your own tests, image and package fingerprinting conventions when onboarding applications outside the starter Python/Docker platform template.
