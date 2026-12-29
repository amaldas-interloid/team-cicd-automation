from dataclasses import dataclass
from typing import Any

import aws_cdk as cdk
from aws_cdk import aws_ecr as ecr

from config_loader import load_config


@dataclass
class InfrastructureConfig:
    environment: str
    stack_properties: dict[str, Any]


def load_infrastructure_config(
    app: cdk.App,
) -> InfrastructureConfig:

    environment = (
        app.node.try_get_context("environment") or "development"
    )

    github_owner = app.node.try_get_context("github-owner")
    github_repository = app.node.try_get_context("github-repository")
    trusted_branch = app.node.try_get_context("trusted-branch")

    github_values = (
        github_owner,
        github_repository,
        trusted_branch,
    )

    if not all(
        isinstance(value, str) and value.strip()
        for value in github_values
    ):
        raise ValueError(
            "CDK context must provide non-empty github-owner, "
            "github-repository, and trusted-branch values"
        )

    config = load_config(environment)
    ecr_config = config["ecr"]
    github_actions_config = config["github_actions"]

    tag_mutability_options = {
        "IMMUTABLE": ecr.TagMutability.IMMUTABLE,
        "MUTABLE": ecr.TagMutability.MUTABLE,
    }

    tag_mutability = tag_mutability_options[
        ecr_config["image_tag_mutability"]
    ]

    stack_properties = {
        "repository_name": ecr_config["repository_name"],
        "image_scan_on_push": ecr_config["image_scan_on_push"],
        "image_tag_mutability": tag_mutability,
        "max_image_count": ecr_config["max_image_count"],
        "github_owner": github_owner,
        "github_repository": github_repository,
        "trusted_branch": trusted_branch,
        "role_name": github_actions_config["role_name"],
        "cdk_deploy_role_name": github_actions_config["cdk_deploy_role_name"],
        "cdk_deploy_trust_mode": github_actions_config[
            "cdk_deploy_trust_mode"
        ],
        "cdk_deploy_trusted_environment": github_actions_config.get(
            "cdk_deploy_trusted_environment"
        ),
        "bootstrap_qualifier": config["bootstrap_qualifier"],
    }

    return InfrastructureConfig(
        environment=environment,
        stack_properties=stack_properties,
    )
