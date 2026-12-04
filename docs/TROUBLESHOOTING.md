# Troubleshooting

- **Python module missing**. Use the interpreter in the local virtual environment. Install hash-locked requirements from the distribution.
- **Dependency marked skipped**. Use `preflight`, install the corresponding locked tool and retry the gate in strict mode. Review the scanner locally with supported diagnostic flags. Sanitized reports deliberately omit scanner stdout.
- **Docker engine unavailable**. Use a supported Linux container engine on the validation host and build the reference image before a container scan. Python HTTP tests work without Docker.
- **Backend or provider initialization**. Use `validate --full` for backend-disabled checks and network access to the public Terraform registry. Keep separate Terraform data directories for development and approved AWS work.
- **OIDC denied**. Check `aud`, the exact repository/branch or environment subject, role boundary, GitHub environment protections and account allowlist.
- **ECS does not stabilize**. Inspect task events and CloudWatch. Verify DNS, ECR API/Docker endpoints, S3 gateway access, logs endpoint and task role. Inspect target group health if using an ALB.
- **Immutable registry tag exists**. Verify the remote digest against the intended build and signature. Preserve the immutable tag and investigate partial publication using the operations guide.
