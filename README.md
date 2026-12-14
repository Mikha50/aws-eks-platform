# Enterprise Amazon EKS DevSecOps Platform (Terraform · Helm · GitHub Actions OIDC · Observability)

[![AWS EKS](https://img.shields.io/badge/AWS-EKS%201.31-FF9900?logo=amazon-aws&logoColor=white)](https://aws.amazon.com/eks/)
[![Terraform](https://img.shields.io/badge/Terraform-Modular%20IaC-623CE4?logo=terraform&logoColor=white)](https://www.terraform.io/)
[![Helm](https://img.shields.io/badge/Helm-v3-0F1689?logo=helm&logoColor=white)](https://helm.sh/)
[![GitHub Actions](https://img.shields.io/badge/CI%2FCD-GitHub%20Actions%20OIDC-2088FF?logo=github-actions&logoColor=white)](https://github.com/features/actions)
[![Trivy](https://img.shields.io/badge/Security-Trivy%20Scanned-1904DA?logo=aquasecurity&logoColor=white)](https://trivy.dev/)
[![Python](https://img.shields.io/badge/Automation-Python%20boto3-3776AB?logo=python&logoColor=white)](https://boto3.amazonaws.com/)

A production-style, modular **Amazon EKS** platform built with **Terraform**, **Helm**, **GitHub Actions (keyless OIDC)**, **AWS KMS / Secrets Manager**, **AWS Load Balancer Controller**, **CloudWatch Container Insights**, and **Python (`boto3`)** automation.

---

## Architecture Overview

```mermaid
flowchart TB
    Dev["Developer Push (main)"] --> GHA["GitHub Actions CI/CD<br/>Helm Lint · Docker Build · Trivy Scan"]
    GHA -->|"OIDC Federation (No Static Keys)"| STS["AWS STS AssumeRoleWithWebIdentity"]
    STS -->|"Immutable SHA Tag"| ECR["Amazon ECR<br/>(KMS Encrypted + Scan on Push)"]
    STS -->|"EKS Access Entry + Helm Upgrade"| EKS

    subgraph VPC["AWS VPC (10.0.0.0/16 · Multi-AZ)"]
        subgraph Public["Public Subnets (1a, 1b)"]
            IGW["Internet Gateway"]
            ALB["Application Load Balancer<br/>(AWS Load Balancer Controller)"]
            NAT["NAT Gateway"]
        end

        subgraph Private["Private Subnets (1a, 1b)"]
            subgraph EKS["Amazon EKS 1.31 (AL2023 Managed Nodes)"]
                App["Flask App Pods (Non-Root UID 10001)<br/>ClusterIP :8080"]
                HPA["Horizontal Pod Autoscaler<br/>(2–5 Replicas @ 50% CPU)"]
                ESO["External Secrets Operator<br/>(IRSA Least Privilege)"]
                CWAgent["CloudWatch Agent & Fluent Bit<br/>(Container Insights)"]
            end
        end
    end

    IGW --> ALB -->|"target-type: ip"| App
    HPA --> App
    ESO -->|"KMS Decrypt"| SM["AWS Secrets Manager<br/>(DB Credentials)"]
    EKS -->|"Control Plane & Pod Logs"| CW["Amazon CloudWatch + SNS Alarm"]
```

---

## Key Engineering & Security Highlights

- **Modular Terraform Infrastructure (`terraform/modules/`):**
  - `vpc`: Multi-AZ VPC (`10.0.0.0/16`), public & private subnets with EKS ALB discovery tags (`kubernetes.io/role/elb`), Internet Gateway, and NAT Gateway.
  - `security`: Customer-Managed **AWS KMS Key** (annual rotation enabled) + **AWS Secrets Manager** secret generated via `random_password` (zero hardcoded credentials).
  - `ecr`: Private **Amazon ECR** repository with **KMS encryption**, **immutable image tags**, **scan-on-push**, and lifecycle cleanup policy.
  - `eks`: **Amazon EKS 1.31** (`API_AND_CONFIG_MAP` access mode), **KMS envelope encryption** for Kubernetes `etcd` Secrets, Control Plane logging (`api`, `audit`, `authenticator`, `controllerManager`, `scheduler`), **OIDC/IRSA** roles, AL2023 Managed Node Group in private subnets, and managed add-ons (`vpc-cni`, `kube-proxy`, `coredns`, `metrics-server`, `amazon-cloudwatch-observability`).
- **Keyless DevSecOps CI/CD (`.github/workflows/ci-cd.yml`):**
  - Validates Helm charts (`helm lint` & `helm template`), builds a hardened non-root container (`UID 10001`), enforces a **Trivy `CRITICAL` vulnerability gate**, authenticates to AWS via **GitHub OIDC** (including GitHub immutable owner/repo subject IDs), pushes commit-SHA tagged images to ECR, and deploys via `helm upgrade --install --wait`.
- **Kubernetes Orchestration & Observability (`helm/eks-app/`):**
  - **AWS Load Balancer Controller** (`target-type: ip` direct Pod routing) + HTTP `/healthz` health checks.
  - **External Secrets Operator** (`external-secrets.io/v1` `ClusterSecretStore` + `ExternalSecret`) syncing secrets from AWS Secrets Manager into KMS-encrypted K8s Secrets via **IRSA**.
  - **HPA (`autoscaling/v2`)** scaling replicas from `2` to `5` at `50%` CPU utilization.
  - **CloudWatch Container Insights** + **CloudWatch Metric Alarm** wired to an **AWS SNS** topic.
- **Python Platform Audit (`scripts/eks_health_check.py`):**
  - `boto3` CLI tool auditing EKS cluster status, KMS encryption, control plane logging, Node Groups, EKS Add-ons, ECR security/scan findings, and Secrets Manager metadata.

---

## Repository Structure

```text
.
├── .github/workflows/ci-cd.yml          # Lint, Trivy scan, OIDC ECR push & Helm deploy
├── app/
│   ├── Dockerfile                       # Hardened python:3.12-slim non-root (UID 10001)
│   ├── app.py                           # Flask app (/healthz, /load, Secrets Manager view)
│   └── requirements.txt
├── helm/eks-app/                        # Helm Chart (Deployment, ClusterIP, ALB Ingress, HPA, ESO)
├── scripts/
│   └── eks_health_check.py              # Python (boto3) cluster, ECR & Secrets audit script
└── terraform/
    ├── main.tf                          # Root module wiring + CloudWatch SNS alarm
    ├── github_oidc.tf                   # GitHub OIDC provider, IAM role & EKS Access Entry
    ├── providers.tf / variables.tf / outputs.tf
    └── modules/
        ├── vpc/
        ├── security/
        ├── ecr/
        └── eks/
```

---

## Verified End-to-End Test Results

- **CI/CD Pipeline:** `Lint, Build & Trivy Scan` and `Push to ECR & Deploy to EKS` succeeded via keyless GitHub OIDC (`aws-actions/configure-aws-credentials@v4`).
- **ALB Ingress:** Served live traffic over AWS ALB (`HTTP/1.1 200 OK` on `/healthz`).
- **Secrets Sync:** `ExternalSecret` reported `SecretSynced / True`, securely injecting `appuser`, `appdb`, and masked password from AWS Secrets Manager.
- **HPA Load Test:** Under concurrent `/load` requests (`214%/50%` CPU), HPA scaled Pods automatically from `2` to `5` (`1/1 Running`, `0` restarts).
- **Observability & Audit:** CloudWatch Container Insights captured live node/pod CPU spikes and cluster metrics; `scripts/eks_health_check.py` reported `Overall Platform Health: HEALTHY`.

---

## Usage & Safe Teardown

```bash
# 1. Provision infrastructure
cd terraform
terraform init
terraform apply

# 2. Configure kubectl & install Helm controllers (ALB Controller + External Secrets Operator)
aws eks update-kubeconfig --region eu-central-1 --name mikha-eks-cluster

# 3. Audit platform health with Python (boto3)
python3 ../scripts/eks_health_check.py

# 4. Safe teardown (uninstall Ingress/ALB before destroying VPC)
helm uninstall prod -n eks-app
terraform destroy
```
