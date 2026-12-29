import pytest
from aws_cdk import App, Stack, aws_ecr as ecr, aws_iam as iam
from aws_cdk.assertions import Template

from infra_constructs.github_oidc import (
    GitHubActionsCdkDeploymentRole,
    GitHubActionsRole,
)


def _create_stack_and_provider():
    app = App()
    stack = Stack(app, "TestGitHubOidcStack")
    provider = iam.OpenIdConnectProvider.from_open_id_connect_provider_arn(
        stack,
        "Provider",
        "arn:aws:iam::123456789012:oidc-provider/token.actions.githubusercontent.com",
    )
    return stack, provider


def _get_trust_statement(stack: Stack, role_name: str) -> dict:
    template = Template.from_stack(stack)
    roles = template.find_resources("AWS::IAM::Role")
    role = next(
        resource
        for resource in roles.values()
        if resource["Properties"].get("RoleName") == role_name
    )
    statements = role["Properties"]["AssumeRolePolicyDocument"]["Statement"]
    assert len(statements) == 1
    return statements[0]


def test_github_actions_role_preserves_branch_trust_policy():
    stack, provider = _create_stack_and_provider()
    repository = ecr.Repository(stack, "Repo", repository_name="test-repo")

    GitHubActionsRole(
        stack,
        "EcrPublisher",
        provider=provider,
        ecr_repository=repository,
        github_owner="acme",
        github_repository="backend-api",
        trusted_branch="main",
        role_name="GitHubActionsECRPublisher",
    )

    statement = _get_trust_statement(stack, "GitHubActionsECRPublisher")
    conditions = statement["Condition"]

    assert (
        conditions["StringEquals"]["token.actions.githubusercontent.com:aud"]
        == "sts.amazonaws.com"
    )
    assert (
        conditions["StringLike"]["token.actions.githubusercontent.com:sub"]
        == "repo:acme/backend-api:ref:refs/heads/main"
    )


@pytest.mark.parametrize(
    ("field_overrides", "expected_error"),
    [
        ({"github_owner": "acme*"}, "wildcard"),
        ({"github_repository": "backend-api?"}, "wildcard"),
        ({"trusted_branch": "*"}, "wildcard"),
        ({"trusted_branch": "main*"}, "wildcard"),
        ({"trusted_branch": "main?"}, "wildcard"),
        ({"github_owner": " acme"}, "whitespace"),
        ({"github_repository": "backend-api "}, "whitespace"),
        ({"trusted_branch": " main "}, "whitespace"),
        ({"role_name": " GitHubActionsECRPublisher"}, "whitespace"),
    ],
)
def test_github_actions_role_rejects_wildcards_and_padding(
    field_overrides,
    expected_error,
):
    stack, provider = _create_stack_and_provider()
    repository = ecr.Repository(stack, "Repo", repository_name="test-repo")

    kwargs = {
        "provider": provider,
        "ecr_repository": repository,
        "github_owner": "acme",
        "github_repository": "backend-api",
        "trusted_branch": "main",
        "role_name": "GitHubActionsECRPublisher",
    }
    kwargs.update(field_overrides)

    with pytest.raises(ValueError, match=expected_error):
        GitHubActionsRole(stack, "EcrPublisher", **kwargs)


@pytest.mark.parametrize("explicit_mode", [False, True])
def test_cdk_deployment_role_branch_trust_mode(explicit_mode: bool):
    stack, provider = _create_stack_and_provider()

    kwargs = {
        "provider": provider,
        "github_owner": "acme",
        "github_repository": "infra",
        "trusted_branch": "release/v1",
        "role_name": "GitHubActionsCDKDeployer",
    }
    if explicit_mode:
        kwargs["trust_mode"] = "branch"

    GitHubActionsCdkDeploymentRole(stack, "DeployRole", **kwargs)

    statement = _get_trust_statement(stack, "GitHubActionsCDKDeployer")
    conditions = statement["Condition"]

    assert (
        conditions["StringEquals"]["token.actions.githubusercontent.com:aud"]
        == "sts.amazonaws.com"
    )
    assert (
        conditions["StringLike"]["token.actions.githubusercontent.com:sub"]
        == "repo:acme/infra:ref:refs/heads/release/v1"
    )


def test_cdk_deployment_role_environment_trust_mode():
    stack, provider = _create_stack_and_provider()

    GitHubActionsCdkDeploymentRole(
        stack,
        "DeployRole",
        provider=provider,
        github_owner="acme",
        github_repository="infra",
        role_name="GitHubActionsCDKDeployer",
        trust_mode="environment",
        trusted_environment="production",
    )

    statement = _get_trust_statement(stack, "GitHubActionsCDKDeployer")
    conditions = statement["Condition"]

    assert (
        conditions["StringEquals"]["token.actions.githubusercontent.com:aud"]
        == "sts.amazonaws.com"
    )
    assert (
        conditions["StringLike"]["token.actions.githubusercontent.com:sub"]
        == "repo:acme/infra:environment:production"
    )


@pytest.mark.parametrize(
    "invalid_mode",
    ["", "   ", "tag", "pull_request", "BRANCH", "Environment", None, 123],
)
def test_cdk_deployment_role_rejects_invalid_trust_mode(invalid_mode):
    stack, provider = _create_stack_and_provider()

    with pytest.raises(ValueError, match="Invalid trust_mode"):
        GitHubActionsCdkDeploymentRole(
            stack,
            "DeployRole",
            provider=provider,
            github_owner="acme",
            github_repository="infra",
            trusted_branch="main",
            trusted_environment="production",
            role_name="GitHubActionsCDKDeployer",
            trust_mode=invalid_mode,
        )


@pytest.mark.parametrize("missing_env", [None, "", "   ", 123])
def test_cdk_deployment_role_rejects_missing_or_empty_environment(missing_env):
    stack, provider = _create_stack_and_provider()

    with pytest.raises(ValueError, match="trusted_environment"):
        GitHubActionsCdkDeploymentRole(
            stack,
            "DeployRole",
            provider=provider,
            github_owner="acme",
            github_repository="infra",
            role_name="GitHubActionsCDKDeployer",
            trust_mode="environment",
            trusted_environment=missing_env,
        )


@pytest.mark.parametrize("missing_branch", [None, "", "   ", 123])
def test_cdk_deployment_role_rejects_missing_or_empty_branch(missing_branch):
    stack, provider = _create_stack_and_provider()

    with pytest.raises(ValueError, match="trusted_branch"):
        GitHubActionsCdkDeploymentRole(
            stack,
            "DeployRole",
            provider=provider,
            github_owner="acme",
            github_repository="infra",
            role_name="GitHubActionsCDKDeployer",
            trust_mode="branch",
            trusted_branch=missing_branch,
        )


@pytest.mark.parametrize("conflicting_env", ["production", "", "   "])
@pytest.mark.parametrize("explicit_mode", [False, True])
def test_cdk_deployment_role_rejects_trusted_environment_in_branch_mode(
    conflicting_env,
    explicit_mode,
):
    stack, provider = _create_stack_and_provider()

    kwargs = {
        "provider": provider,
        "github_owner": "acme",
        "github_repository": "infra",
        "role_name": "GitHubActionsCDKDeployer",
        "trusted_branch": "main",
        "trusted_environment": conflicting_env,
    }
    if explicit_mode:
        kwargs["trust_mode"] = "branch"

    with pytest.raises(
        ValueError,
        match="trusted_environment must not be provided when trust_mode is 'branch'",
    ):
        GitHubActionsCdkDeploymentRole(stack, "DeployRole", **kwargs)


@pytest.mark.parametrize("conflicting_branch", ["main", "", "   "])
def test_cdk_deployment_role_rejects_trusted_branch_in_environment_mode(
    conflicting_branch,
):
    stack, provider = _create_stack_and_provider()

    with pytest.raises(
        ValueError,
        match="trusted_branch must not be provided when trust_mode is 'environment'",
    ):
        GitHubActionsCdkDeploymentRole(
            stack,
            "DeployRole",
            provider=provider,
            github_owner="acme",
            github_repository="infra",
            role_name="GitHubActionsCDKDeployer",
            trust_mode="environment",
            trusted_branch=conflicting_branch,
            trusted_environment="production",
        )


@pytest.mark.parametrize(
    ("field_overrides", "expected_error"),
    [
        ({"github_owner": "acme*"}, "wildcard"),
        ({"github_repository": "infra?"}, "wildcard"),
        ({"trusted_branch": "feature/*"}, "wildcard"),
        (
            {"trust_mode": "environment", "trusted_environment": "prod*"},
            "wildcard",
        ),
        (
            {"trust_mode": "environment", "trusted_environment": "prod?"},
            "wildcard",
        ),
        ({"github_owner": " acme"}, "whitespace"),
        ({"github_repository": "infra "}, "whitespace"),
        ({"trusted_branch": " main "}, "whitespace"),
        ({"role_name": " GitHubActionsCDKDeployer"}, "whitespace"),
        ({"bootstrap_qualifier": "hnb659fds "}, "whitespace"),
        (
            {"trust_mode": "environment", "trusted_environment": " prod "},
            "whitespace",
        ),
    ],
)
def test_cdk_deployment_role_rejects_wildcards_and_padding(
    field_overrides,
    expected_error,
):
    stack, provider = _create_stack_and_provider()

    kwargs = {
        "provider": provider,
        "github_owner": "acme",
        "github_repository": "infra",
        "role_name": "GitHubActionsCDKDeployer",
    }
    if field_overrides.get("trust_mode") != "environment":
        kwargs["trusted_branch"] = "main"
    kwargs.update(field_overrides)

    with pytest.raises(ValueError, match=expected_error):
        GitHubActionsCdkDeploymentRole(stack, "DeployRole", **kwargs)


@pytest.mark.parametrize(
    ("invalid_qualifier", "expected_error"),
    [
        (None, "non-empty string"),
        ("", "non-empty string"),
        ("   ", "non-empty string"),
        (123, "non-empty string"),
        (" devh659fds", "whitespace"),
        ("devh659fds ", "whitespace"),
        ("devh659fds\n", "whitespace"),
        ("dev h659", "whitespace"),
        ("*", "wildcard"),
        ("dev*", "wildcard"),
        ("dev?", "wildcard"),
        ("devh659fds1", "at most 10 characters"),
        ("DEVH659FDS", "lowercase alphanumeric"),
        ("dev-659fds", "lowercase alphanumeric"),
        ("dev_659fds", "lowercase alphanumeric"),
    ],
)
def test_cdk_deployment_role_rejects_invalid_bootstrap_qualifier(
    invalid_qualifier,
    expected_error,
):
    stack, provider = _create_stack_and_provider()

    with pytest.raises(
        ValueError,
        match=f"bootstrap_qualifier.*{expected_error}",
    ):
        GitHubActionsCdkDeploymentRole(
            stack,
            "DeployRole",
            provider=provider,
            github_owner="acme",
            github_repository="infra",
            trusted_branch="main",
            role_name="GitHubActionsCDKDeployer",
            bootstrap_qualifier=invalid_qualifier,
        )
