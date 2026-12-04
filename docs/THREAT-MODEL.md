# Threat model

Assets include GitHub workflow definitions, OIDC identities, immutable application manifests, deployment plans, state objects, logs and the ZIP. Trust boundaries span untrusted source changes, hosted runner jobs, customer GitHub approvals, Sigstore services and AWS.

| Threat | Control | Residual risk |
|---|---|---|
| Pull request reaches AWS | Read-only CI; no OIDC token on PR; manual cloud workflows and exact subjects | Compromise of trusted-branch integrity remains privileged. |
| Plan leak through artifact | Sanitized summary and symmetric encrypted hand-off, one-day retention | The plan encryption secret must be limited to trusted workflows and rotated. |
| Plan substituted after review | SHA-256 from the approved workflow and recomputation immediately before apply | A reviewer must evaluate code and configuration in addition to the summarized changes. |
| Registry tag substitution | ECR immutability, digest references and signature plus attestation identity verification | Externally compromised Sigstore or identity policy can undermine assurance. |
| State tampering or exposure | Restricted roles, state-key scoping, versioning, lock and TLS | Administrators and break-glass roles retain power. Monitor and audit them. |
| Runtime network exposure | Private task subnets, no public IP, optional TLS ALB, task ingress restricted to ALB | Optional external security groups can expand access. Review those separately. |
| Dependency or tool compromise | Version/hash locks, official release sources, scanning and candidate attestation | Mutable security databases and hosted runners remain trust dependencies. |

Follow [Security](../SECURITY.md) for reporting. The permission boundary and GitHub environment settings are buyer responsibilities.
