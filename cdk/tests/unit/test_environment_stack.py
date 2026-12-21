import pytest

from aws_cdk import App, aws_ecr as ecr
from aws_cdk.assertions import Template

from config_loader import load_config
from stacks.python_infrastructure_stack import (
    PythonInfrastructureStack,
)


def _find_role_by_name(template: Template, role_name: str):
    roles = template.find_resources("AWS::IAM::Role")
    return next(
        resource
        for resource in roles.values()
        if resource["Properties"].get("RoleName") == role_name
    )


@pytest.mark.parametrize(
    ("environment", "expected_repository", "expected_deploy_sub"),
    [
        (
            "development",
            "expense-tracker-dev",
            "repo:OWNER/REPOSITORY:ref:refs/heads/main",
        ),
        (
            "staging",
            "expense-tracker-staging",
            "repo:OWNER/REPOSITORY:ref:refs/heads/main",
        ),
        (
            "production",
            "expense-tracker-prod",
            "repo:OWNER/REPOSITORY:environment:production",
        ),
    ],
)
def test_environment_creates_correct_stack(
    environment,
    expected_repository,
    expected_deploy_sub,
):
    app = App()

    config = load_config(environment)

    stack_id = f"PythonInfrastructureStack-{environment}"

    stack = PythonInfrastructureStack(
        app,
        stack_id,
        repository_name=config["ecr"]["repository_name"],
        image_scan_on_push=True,
        image_tag_mutability=ecr.TagMutability.IMMUTABLE,
        max_image_count=10,
        github_owner="OWNER",
        github_repository="REPOSITORY",
        trusted_branch="main",
        role_name=config["github_actions"]["role_name"],
        cdk_deploy_role_name=config["github_actions"]["cdk_deploy_role_name"],
        cdk_deploy_trust_mode=config["github_actions"][
            "cdk_deploy_trust_mode"
        ],
        cdk_deploy_trusted_environment=config["github_actions"].get(
            "cdk_deploy_trusted_environment"
        ),
        oidc_provider_arn=(
            "arn:aws:iam::123456789012:"
            "oidc-provider/token.actions.githubusercontent.com"
        ),
    )

    assert stack.node.id == stack_id

    template = Template.from_stack(stack)

    template.has_resource_properties(
        "AWS::ECR::Repository",
        {
            "RepositoryName": expected_repository,
        },
    )

    ecr_role = _find_role_by_name(
        template, config["github_actions"]["role_name"]
    )
    ecr_conditions = ecr_role["Properties"]["AssumeRolePolicyDocument"][
        "Statement"
    ][0]["Condition"]
    assert (
        ecr_conditions["StringEquals"][
            "token.actions.githubusercontent.com:aud"
        ]
        == "sts.amazonaws.com"
    )
    assert (
        ecr_conditions["StringLike"]["token.actions.githubusercontent.com:sub"]
        == "repo:OWNER/REPOSITORY:ref:refs/heads/main"
    )

    deploy_role = _find_role_by_name(
        template, config["github_actions"]["cdk_deploy_role_name"]
    )
    deploy_conditions = deploy_role["Properties"]["AssumeRolePolicyDocument"][
        "Statement"
    ][0]["Condition"]
    assert (
        deploy_conditions["StringEquals"][
            "token.actions.githubusercontent.com:aud"
        ]
        == "sts.amazonaws.com"
    )
    assert (
        deploy_conditions["StringLike"][
            "token.actions.githubusercontent.com:sub"
        ]
        == expected_deploy_sub
    )
