# AWS Well-Architected alignment

| Pillar | Design decision | Trade-off and owner action |
|---|---|---|
| Operational excellence | Versioned inputs, automated checks and an approval path for the exact saved plan | The owner configures branch review and alert ownership. |
| Security | OIDC roles, state protection, private tasks and proven image identity checks | Verify policy scope, log handling and Sigstore access in the buyer account. |
| Reliability | Two-AZ network options, ECS deployment circuit breaker, S3 versioning | A reference task count of one provides no multi-task availability guarantee. |
| Performance efficiency | Optional managed compute and short local feedback loops | Size tasks and set concurrency from measured demand. |
| Cost optimization | Cloud resources disabled by default; ECR and ECS optional | Compare NAT, PrivateLink and externally managed egress. |
| Sustainability | Lightweight runtime and explicit resource enablement | Set capacity and registry retention from actual usage. |

This is a design mapping and makes no certification claim. [AWS Well-Architected Framework](https://aws.amazon.com/architecture/well-architected/)
