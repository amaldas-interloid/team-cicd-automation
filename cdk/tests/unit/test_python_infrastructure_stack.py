import json

import pytest
from aws_cdk import App, aws_ecr as ecr
from aws_cdk.assertions import Match, Template

from stacks.github_identity_stack import GitHubIdentityStack
from stacks.python_infrastructure_stack import PythonInfrastructureStack


def create_template(
    repository_name="expense-tracker-test",
    image_scan_on_push=True,
    image_tag_mutability=ecr.TagMutability.IMMUTABLE,
    max_image_count=10,
    github_owner="test-owner",
    github_repository="test-repository",
    trusted_branch="main",
    role_name="GitHubActionsECRPublisher",
):
    app = App()

    stack = PythonInfrastructureStack(
        app,
        "TestPythonInfrastructureStack",
        repository_name=repository_name,
        image_scan_on_push=image_scan_on_push,
        image_tag_mutability=image_tag_mutability,
        max_image_count=max_image_count,
        github_owner=github_owner,
        github_repository=github_repository,
        trusted_branch=trusted_branch,
        role_name=role_name,
        oidc_provider_arn=(
             "arn:aws:iam::123456789012:"
            "oidc-provider/token.actions.githubusercontent.com"
        ),
    )

    return Template.from_stack(stack)

# ECR tests

def test_ecr_repository_configuration():
    template = create_template()

    template.has_resource_properties(
        "AWS::ECR::Repository",
        {
            "RepositoryName": "expense-tracker-test",
            "ImageScanningConfiguration": {
                "ScanOnPush": True,
            },
            "ImageTagMutability": "IMMUTABLE",
        },
    )


def test_ecr_lifecycle_policy():
    template = create_template()

    resources = template.find_resources("AWS::ECR::Repository")
    repository = next(iter(resources.values()))

    lifecycle_policy = json.loads(
        repository["Properties"]["LifecyclePolicy"]["LifecyclePolicyText"]
    )

    rule = lifecycle_policy["rules"][0]

    assert rule["selection"]["countNumber"] == 10
    assert rule["selection"]["countType"] == "imageCountMoreThan"


def test_ecr_repository_retention():
    template = create_template()

    resources = template.find_resources("AWS::ECR::Repository")
    repository = next(iter(resources.values()))

    assert repository["DeletionPolicy"] == "Retain"
    assert repository["UpdateReplacePolicy"] == "Retain"


def test_ecr_repository_custom_configuration():
    template = create_template(
        repository_name="custom-test-repository",
        image_scan_on_push=False,
        image_tag_mutability=ecr.TagMutability.MUTABLE,
        max_image_count=5,
    )

    template.has_resource_properties(
        "AWS::ECR::Repository",
        {
            "RepositoryName": "custom-test-repository",
            "ImageScanningConfiguration": {
                "ScanOnPush": False,
            },
            "ImageTagMutability": "MUTABLE",
        },
    )

    resources = template.find_resources("AWS::ECR::Repository")
    repository = next(iter(resources.values()))

    lifecycle_policy = json.loads(
        repository["Properties"]["LifecyclePolicy"]["LifecyclePolicyText"]
    )

    assert lifecycle_policy["rules"][0]["selection"]["countNumber"] == 5


# GitHub OIDC provider tests


def test_github_oidc_provider_configuration():
    app = App()

    stack = GitHubIdentityStack(
        app,
        "TestGitHubIdentityStack",
    )

    template = Template.from_stack(stack)

    template.has_resource_properties(
        "AWS::IAM::OIDCProvider",
        {
            "Url": "https://token.actions.githubusercontent.com",
            "ClientIdList": ["sts.amazonaws.com"],
            "ThumbprintList": [
                "ab9d0263244dd0326eb67015705a667e79cfe998"
            ],
        },
    )


def test_github_actions_role_configuration():
    template = create_template(
        github_owner="vikram-interloid",
        github_repository="expense_traker-api",
        trusted_branch="feature/authentication",
    )

    role = next(
        resource
        for resource in template.find_resources("AWS::IAM::Role").values()
        if resource["Properties"].get("RoleName")
        == "GitHubActionsECRPublisher"
    )

    assert (
        role["Properties"]["Description"]
        == "GitHub Actions role for publishing container images to ECR"
    )
    assert "Expense Tracker" not in role["Properties"]["Description"]

    trust_policy = role["Properties"]["AssumeRolePolicyDocument"]
    statement = trust_policy["Statement"][0]

    conditions = statement["Condition"]

    assert (
        conditions["StringEquals"][
            "token.actions.githubusercontent.com:aud"
        ]
        == "sts.amazonaws.com"
    )

    assert (
        conditions["StringLike"][
            "token.actions.githubusercontent.com:sub"
        ]
        == "repo:vikram-interloid/expense_traker-api:"
            "ref:refs/heads/feature/authentication"
    )



def test_github_actions_role_has_ecr_permissions():
    template = create_template()

    resources = template.find_resources("AWS::IAM::Role")

    role = next(
        resource
        for resource in resources.values()
        if resource["Properties"].get("RoleName")
        == "GitHubActionsECRPublisher"
    )

    policies = role["Properties"]["Policies"]

    ecr_policy = next(
        policy
        for policy in policies
        if policy["PolicyName"] == "ECRImagePublishing"
    )

    statements = ecr_policy["PolicyDocument"]["Statement"]

    def normalize_actions(statement):
        actions = statement["Action"]
        return {actions} if isinstance(actions, str) else set(actions)

    # Authentication token permission
    assert any(
        "ecr:GetAuthorizationToken" in normalize_actions(statement)
        and statement["Resource"] == "*"
        for statement in statements
    )

    # ECR publishing permissions
    publish_actions = {
        "ecr:BatchCheckLayerAvailability",
        "ecr:InitiateLayerUpload",
        "ecr:UploadLayerPart",
        "ecr:CompleteLayerUpload",
        "ecr:PutImage",
        "ecr:BatchGetImage",
    }

    ecr_logical_id = next(iter(template.find_resources("AWS::ECR::Repository")))
    expected_repo_arn = {"Fn::GetAtt": [ecr_logical_id, "Arn"]}

    repo_scoped_statement = next(
        statement
        for statement in statements
        if statement["Resource"] == expected_repo_arn
    )

    assert publish_actions == normalize_actions(repo_scoped_statement)


def test_stack_outputs():
    template = create_template()

    ecr_logical_id = next(iter(template.find_resources("AWS::ECR::Repository")))
    role_logical_id = next(iter(template.find_resources("AWS::IAM::Role")))

    template.has_output(
        "EcrRepositoryName",
        {
            "Value": {"Ref": ecr_logical_id},
            "Description": Match.any_value(),
        },
    )

    template.has_output(
        "EcrRepositoryUri",
        {
            "Value": Match.any_value(),
            "Description": Match.any_value(),
        },
    )

    template.has_output(
        "GitHubActionsRoleArn",
        {
            "Value": {"Fn::GetAtt": [role_logical_id, "Arn"]},
            "Description": Match.any_value(),
        },
    )


def test_invalid_oidc_provider_arn_raises():
    app = App()

    with pytest.raises(ValueError, match="oidc_provider_arn"):
        PythonInfrastructureStack(
            app,
            "TestPythonInfrastructureStack",
            repository_name="expense-tracker-test",
            image_scan_on_push=True,
            image_tag_mutability=ecr.TagMutability.IMMUTABLE,
            max_image_count=10,
            github_owner="test-owner",
            github_repository="test-repository",
            trusted_branch="main",
            role_name="GitHubActionsECRPublisher",
            oidc_provider_arn="   ",
        )


def test_invalid_github_role_inputs_raise():
    app = App()

    with pytest.raises(ValueError, match="must be non-empty strings"):
        PythonInfrastructureStack(
            app,
            "TestPythonInfrastructureStack",
            repository_name="expense-tracker-test",
            image_scan_on_push=True,
            image_tag_mutability=ecr.TagMutability.IMMUTABLE,
            max_image_count=10,
            github_owner="",
            github_repository="test-repository",
            trusted_branch="main",
            role_name="GitHubActionsECRPublisher",
            oidc_provider_arn=(
                "arn:aws:iam::123456789012:"
                "oidc-provider/token.actions.githubusercontent.com"
            ),
        )

