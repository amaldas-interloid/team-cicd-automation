import pytest

from aws_cdk import App
from aws_cdk.assertions import Template

from aws_cdk import App, aws_ecr as ecr
from config_loader import load_config
from stacks.python_infrastructure_stack import (
    PythonInfrastructureStack,
)


@pytest.mark.parametrize(
    ("environment", "expected_repository"),
    [
        ("development", "expense-tracker-dev"),
        ("staging", "expense-tracker-staging"),
        ("production", "expense-tracker-prod"),
    ],
)
def test_environment_creates_correct_stack(
    environment,
    expected_repository,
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
        github_owner="test-owner",
        github_repository="test-repository",
        trusted_branch="main",
        role_name="GitHubActionsECRPublisher",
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
