# Compatibility

| Component | Supported or expected | Evidence |
|---|---|---|
| Windows x86-64 | PowerShell 7, CPython 3.10–3.14, Git for Windows Bash for shell syntax checks | Local evidence in the final report |
| Linux x86-64 | Bash, CPython 3.10–3.14 and PowerShell 7 for the cross-OS parser check | Locked CI runner and tool assets |
| Terraform | 1.11 or later before 2.0; AWS provider 6.3.0; CI target 1.13.5 | Cross-platform provider hashes and credential-isolated checks |
| Docker | Linux x86-64 engine with local filesystem scanning | The engine must be separately available |
| GitHub | GitHub-hosted Ubuntu 24.04/Windows 2025; compatible environments and reviewers | Workflow syntax checked separately from execution |
| Cloud | AWS commercial partition, AWS CLI v2, regional ECS, ECR, Logs, KMS and PrivateLink as selected | Live buyer acceptance required |

Binary archives are locked by platform. Baseline Python runtime dependencies are installed by hash. Scanner top-level Python packages are pinned in `versions.lock`; their transitive resolver graph can evolve separately. Scanner DB updates may modify results between builds. Choose a tested host from the matrix and confirm the detailed [validation report](../FINAL-ENGINEERING-REPORT.md).
