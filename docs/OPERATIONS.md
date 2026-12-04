# Operations

| Command | Purpose | Usual outcome |
|---|---|---|
| `install` | Create a local environment or copy selected onboarding files | Installed or preserved files |
| `configure` | Validate YAML and render deterministic inputs | Output beneath `.platform/generated/` |
| `preflight` | Discover executable versions and Docker readiness | JSON observations |
| `validate`, `scan` | Run static, unit, mock and security checks | Pass, fail or skipped per check |
| `report` | Consolidate existing JSON, optionally HTML | Files under `.platform/reports/` |
| `package`, `version` | Build, verify or identify a distribution | ZIP and SHA-256 or version |
| `plan`, `deploy`, `status` | Authorized reviewed infrastructure delivery | Configured workload observation |
| `publish`, `rollback` | Authorized signed publication and application recovery | Digest verification or ECS stability |

CLI codes are 0 for success, 1 for a failing or strict-mode skipped check, 2 for input or operation failure and 130 for interruption. Use `--json-log` for structured error messages.

## Application rollback

Record the known-good task definition ARN and signed image digest in release records. During an incident, dispatch the protected **Restore a signed ECS revision** workflow or use `rollback --task-definition ARN --approve-rollback --confirm-account ACCOUNT` with an approved temporary role. Verification checks the account, region, task family, configured ECR repository, Sigstore signing identity, SBOM attestation and stable ECS primary deployment. Keep the relevant task revision available and signed image in ECR. Reconcile the desired configuration with the restored digest and review a new infrastructure plan after the incident.

## Infrastructure recovery

Review the actual resource condition, recent state version, jobs and change approvals. Confirm no writer is active before any manual lock recovery. Use a protected copy of a versioned state snapshot to compare state with reality. Obtain new approval for recovery. A normal apply cannot execute delete or replace steps through this CLI. Any approved destructive recovery is an organization-operated change under its own controls. Keep credentials and state in approved storage and rotate sessions following the incident.
