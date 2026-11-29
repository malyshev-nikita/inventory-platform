# Inventory Platform: FastAPI on AWS EKS

[![CI](../../actions/workflows/ci.yml/badge.svg)](../../actions/workflows/ci.yml)

A small production-style platform: a Python inventory API packaged as a container, deployed to
Kubernetes on AWS with Terraform, Helm and GitHub Actions, and monitored with Prometheus and Grafana.

I built this repository from scratch as a public example of the stack I work with day to day.
The real projects belong to clients and can't be published, so the business logic here is
deliberately simple (stock items and stock adjustments), and the focus is on infrastructure,
delivery and operability.

## Architecture

```mermaid
flowchart LR
    dev[Developer] -->|push| gh[GitHub Actions]
    gh -->|OIDC, no static keys| iam[IAM role]
    gh -->|docker push| ecr[(ECR)]
    gh -->|helm upgrade| eks

    subgraph vpc["AWS VPC, 3 AZs"]
        alb[ALB] --> eks
        subgraph eks["EKS cluster, private subnets"]
            api[inventory-api pods<br/>HPA + PDB]
        end
        api --> rds[(RDS PostgreSQL<br/>database subnets)]
    end

    sm[Secrets Manager] -.->|DB password| api
    prom[Prometheus] -->|/metrics| api
    graf[Grafana] --> prom
```

## What's inside

| Path | Contents |
| --- | --- |
| `service/` | FastAPI + SQLAlchemy (async) API, Prometheus metrics, health/readiness probes, tests, multi-stage Dockerfile running as non-root |
| `infra/terraform/` | VPC (public/private/database subnets), EKS with a managed node group, RDS PostgreSQL, ECR, GitHub OIDC role scoped to one namespace |
| `helm/inventory-api/` | Deployment with zero-downtime rolling updates, HPA, PodDisruptionBudget, optional ALB Ingress and ServiceMonitor |
| `monitoring/` | Prometheus scrape config and a provisioned Grafana dashboard (RPS, p95 latency, 5xx rate) |
| `.github/workflows/` | CI on every push (lint, tests, image build, `terraform validate`, `helm lint`) and a manual deploy workflow |

## Run locally

Requires Docker.

```bash
docker compose up --build
```

- API docs: http://localhost:8000/docs
- Prometheus: http://localhost:9090
- Grafana: http://localhost:3000 (dashboard "Inventory API")

Try it:

```bash
curl -X POST localhost:8000/items -H 'Content-Type: application/json' \
  -d '{"sku": "BRICK-M150", "name": "Brick M150", "quantity": 500}'
curl -X POST localhost:8000/items/1/adjust -H 'Content-Type: application/json' -d '{"delta": -120}'
curl localhost:8000/items
```

Run the tests without Docker:

```bash
cd service
pip install -r requirements.txt -r requirements-dev.txt
pytest
```

## Deploy to AWS

> This creates billable resources (EKS control plane, NAT gateway, RDS). Destroy them when done.

```bash
cd infra/terraform
cp terraform.tfvars.example terraform.tfvars   # set github_repository
terraform init
terraform apply
```

Then:

1. Set repository variables from `terraform output`: `AWS_REGION`, `AWS_DEPLOY_ROLE_ARN`,
   `ECR_REPOSITORY_URL`, `EKS_CLUSTER_NAME`.
2. Create the `inventory` namespace and an `inventory-db` secret with a `DATABASE_URL` key
   (in a real setup External Secrets Operator syncs it from the RDS-managed secret).
3. Run the **Deploy** workflow from the Actions tab.

Tear down with `terraform destroy`.

## Design decisions

- **No long-lived AWS keys in CI.** GitHub Actions assumes an IAM role through OIDC; the trust
  policy allows only the `main` branch of this repository, and the role can deploy only to the
  application namespace through an EKS access entry.
- **Database password never touches Terraform state.** RDS generates it and keeps it in
  Secrets Manager (`manage_master_user_password`).
- **Network isolation.** Nodes run in private subnets, the database sits in separate database
  subnets and accepts connections only from the node security group.
- **Safe rollouts.** `maxUnavailable: 0`, a readiness probe that checks the database, and a
  PodDisruptionBudget keep the API available during deploys and node drains.
- **Bounded metrics.** Requests are labelled by route template (`/items/{item_id}`), not raw
  path, so the number of Prometheus series doesn't grow with traffic.
- **Cost-aware defaults.** A single NAT gateway and a small RDS instance outside `prod`;
  Multi-AZ and deletion protection are switched on by variables.

## Possible next steps

- Alembic migrations instead of `CREATE_TABLES` on start-up
- External Secrets Operator and AWS Load Balancer Controller installed via Terraform
- Staging/prod environments with separate state and promotion between them
