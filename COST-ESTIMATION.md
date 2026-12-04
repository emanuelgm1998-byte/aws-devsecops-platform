# Estimated operating costs

**Basis** · 4 December 2026 · USD per 730-hour month · N. Virginia `us-east-1` · public on-demand examples, before taxes, discounts and credits. These figures are modeling assumptions from public pricing and AWS solution examples.

| Profile and example | Volume | Estimated AWS monthly subtotal |
|---|---|---:|
| Starter local | Zero AWS resources | $0.00 |
| Professional ECR only | 5 GB ECR, S3 state of 0.1 GB with 100 PUT and 1,000 GET | $0.50 + about $0.01 |
| Professional optional ECS | Previous example plus 1 × 0.25 vCPU and 0.5 GiB for 730h, 1 GB logs ingestion and 1 GB retained | About $10.05 before networking and KMS |
| Enterprise, two isolated environments | 2 × the ECS example above | About $20.10 before networking, KMS and audit options |

ECR uses $0.10/GB-month. Same-region ECR transfer to ECS is free in the pricing example. The illustrated S3 tier uses about $0.023/GB-month plus request charges. Fargate uses $0.04048/vCPU-h and $0.004445/GiB-h, or about $9.01 per task-month. Log ingestion uses $0.50/GB and the example assumes $0.03/GB retained. Estimate separately for new image builds, logs, audit events and taxes. [ECR](https://aws.amazon.com/ecr/pricing/) · [S3](https://aws.amazon.com/s3/pricing/) · [Fargate](https://aws.amazon.com/fargate/pricing/) · [CloudWatch](https://aws.amazon.com/cloudwatch/pricing/)

| Optional cost | Example budgeting method |
|---|---|
| Two NAT gateways | 2 × 730h × $0.045 plus two public IPv4 addresses, $0.045 per GB processed and transfer per traffic path. Roughly $73.00/month before bytes. |
| Private interface endpoints | Three interface endpoints across two AZs, about $43.21/month in the published example; add data processing. S3 gateway endpoint avoids interface-hour charges for S3. |
| Internet-facing ALB | Public AWS example $19.35/month plus separately metered IPv4 if applicable; actual LCU depends on requests, connections and traffic. Include the opt-in regional WAF and its log group and S3 access log storage. |
| KMS and CloudTrail | A customer managed key example is $1/key-month plus requests. ECS requires a customer KMS key for logging, and Container Insights adds metric charges. Include state logging, optional replication, flow logs, existing trail storage and data events. |
| GitHub Actions | At published hosted runner list rates, 150 Linux × $0.006 and 30 Windows × $0.010 ≈ $1.20 before plan allowances and artifact storage. |
| Data transfer and external services | Estimate cross-AZ, cross-region and internet traffic, scanning databases, Sigstore availability and any optional paid service separately. |

These options are disabled in Development Mode. Use region-specific rates and buyer-specific quantities for an approval estimate. [VPC](https://aws.amazon.com/vpc/pricing/) · [AWS solution cost example](https://docs.aws.amazon.com/solutions/latest/distributed-load-testing-on-aws/cost.html) · [AWS KMS](https://aws.amazon.com/kms/pricing/) · [CloudTrail](https://aws.amazon.com/cloudtrail/pricing/) · [GitHub Actions](https://docs.github.com/en/billing/reference/actions-runner-pricing)
