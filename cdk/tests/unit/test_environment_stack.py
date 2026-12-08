import pytest

from aws_cdk import App
from aws_cdk.assertions import Template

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
        repository_name=config["repository_name"],
    )

    assert stack.node.id == stack_id

    template = Template.from_stack(stack)

    template.has_resource_properties(
        "AWS::ECR::Repository",
        {
            "RepositoryName": expected_repository,
        },
    )
