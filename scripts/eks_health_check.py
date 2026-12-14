#!/usr/bin/env python3
"""Pre-flight and post-deploy audit script for the EKS platform using boto3."""

import argparse
import sys
import boto3
from botocore.exceptions import ClientError


def audit_eks(eks_client, cluster_name: str) -> bool:
    print(f"\n=== EKS Cluster Audit: {cluster_name} ===")
    healthy = True
    try:
        cluster = eks_client.describe_cluster(name=cluster_name)["cluster"]
    except ClientError as exc:
        print(f"[ERROR] Failed to describe cluster: {exc}")
        return False

    status = cluster["status"]
    version = cluster["version"]
    kms_encrypted = bool(cluster.get("encryptionConfig"))
    logging_types = [
        t
        for cfg in cluster.get("logging", {}).get("clusterLogging", [])
        if cfg.get("enabled")
        for t in cfg.get("types", [])
    ]

    print(f"Status          : {status}")
    print(f"K8s Version     : {version}")
    print(f"KMS Encryption  : {'Enabled' if kms_encrypted else 'Disabled'}")
    print(f"Control Logs    : {', '.join(logging_types) or 'None'}")

    if status != "ACTIVE":
        healthy = False

    # Node Groups
    ng_names = eks_client.list_nodegroups(clusterName=cluster_name).get("nodegroups", [])
    print(f"\n--- Managed Node Groups ({len(ng_names)}) ---")
    for ng_name in ng_names:
        ng = eks_client.describe_nodegroup(clusterName=cluster_name, nodegroupName=ng_name)["nodegroup"]
        sc = ng["scalingConfig"]
        print(
            f"- {ng_name}: status={ng['status']}, types={ng['instanceTypes']}, "
            f"scaling(min={sc['minSize']}, desired={sc['desiredSize']}, max={sc['maxSize']})"
        )
        if ng["status"] != "ACTIVE":
            healthy = False

    # Add-ons
    addons = eks_client.list_addons(clusterName=cluster_name).get("addons", [])
    print(f"\n--- EKS Add-ons ({len(addons)}) ---")
    for addon_name in addons:
        addon = eks_client.describe_addon(clusterName=cluster_name, addonName=addon_name)["addon"]
        print(f"- {addon_name}: status={addon['status']} (version={addon['addonVersion']})")
        if addon["status"] not in ("ACTIVE", "DEGRADED"):
            healthy = False
        if addon["status"] != "ACTIVE":
            healthy = False

    return healthy


def audit_ecr(ecr_client, repo_name: str) -> bool:
    print(f"\n=== ECR Repository Audit: {repo_name} ===")
    try:
        repo = ecr_client.describe_repositories(repositoryNames=[repo_name])["repositories"][0]
    except ClientError as exc:
        print(f"[ERROR] Failed to describe ECR repository: {exc}")
        return False

    print(f"URI             : {repo['repositoryUri']}")
    print(f"Tag Mutability  : {repo['imageTagMutability']}")
    print(f"Scan on Push    : {repo['imageScanningConfiguration']['scanOnPush']}")
    print(f"Encryption Type : {repo['encryptionConfiguration']['encryptionType']}")

    images = ecr_client.describe_images(repositoryName=repo_name).get("imageDetails", [])
    print(f"Stored Images   : {len(images)}")
    for img in sorted(images, key=lambda x: x.get("imagePushedAt", ""), reverse=True)[:5]:
        tags = ", ".join(img.get("imageTags", ["<untagged>"]))
        findings = img.get("imageScanFindingsSummary", {}).get("findingSeverityCounts", {})
        print(f"- tags=[{tags}] | size={round(img['imageSizeInBytes'] / 1048576, 2)} MB | scan={findings or 'pending/clean'}")

    return True


def audit_secret(sm_client, secret_name: str) -> bool:
    print(f"\n=== Secrets Manager Audit: {secret_name} ===")
    try:
        meta = sm_client.describe_secret(SecretId=secret_name)
    except ClientError as exc:
        print(f"[ERROR] Failed to describe secret: {exc}")
        return False

    print(f"ARN             : {meta['ARN']}")
    print(f"KMS Key ID      : {meta.get('KmsKeyId', 'aws/secretsmanager (default)')}")
    print(f"Last Changed    : {meta.get('LastChangedDate')}")
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit EKS cluster, ECR, and Secrets Manager health")
    parser.add_argument("--region", default="eu-central-1")
    parser.add_argument("--cluster", default="mikha-eks-cluster")
    parser.add_argument("--ecr-repo", default="eks-platform-app")
    parser.add_argument("--secret-name", default="eks-platform/db-credentials")
    args = parser.parse_args()

    session = boto3.Session(region_name=args.region)
    eks_ok = audit_eks(session.client("eks"), args.cluster)
    ecr_ok = audit_ecr(session.client("ecr"), args.ecr_repo)
    sec_ok = audit_secret(session.client("secretsmanager"), args.secret_name)

    overall = eks_ok and ecr_ok and sec_ok
    print(f"\n=== Overall Platform Health: {'HEALTHY' if overall else 'UNHEALTHY'} ===")
    return 0 if overall else 1


if __name__ == "__main__":
    sys.exit(main())
