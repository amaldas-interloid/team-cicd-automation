import json

import pytest
from aws_cdk import (
    App,
    DefaultStackSynthesizer,
    Environment,
    Stack,
    aws_ecr as ecr,
    aws_iam as iam,
)
from aws_cdk.assertions import Match, Template

from infra_constructs.github_oidc import GitHubActionsCdkDeploymentRole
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
    cdk_deploy_role_name="GitHubActionsCDKDeployer",
    cdk_deploy_trust_mode="branch",
    cdk_deploy_trusted_environment=None,
    bootstrap_qualifier=None,
    env=None,
):
    app = App()

    stack_kwargs = {}
    if bootstrap_qualifier is not None:
        stack_kwargs["bootstrap_qualifier"] = bootstrap_qualifier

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
        cdk_deploy_role_name=cdk_deploy_role_name,
        cdk_deploy_trust_mode=cdk_deploy_trust_mode,
        cdk_deploy_trusted_environment=cdk_deploy_trusted_environment,
        oidc_provider_arn=(
            "arn:aws:iam::123456789012:"
            "oidc-provider/token.actions.githubusercontent.com"
        ),
        env=env,
        **stack_kwargs,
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


def _find_role_by_name(template: Template, role_name: str):
    roles = template.find_resources("AWS::IAM::Role")
    return next(
        (logical_id, resource)
        for logical_id, resource in roles.items()
        if resource["Properties"].get("RoleName") == role_name
    )


def _normalize_actions(statement):
    actions = statement["Action"]
    return {actions} if isinstance(actions, str) else set(actions)


def test_github_actions_cdk_deploy_role_trust_and_separation():
    template = create_template(
        github_owner="vikram-interloid",
        github_repository="expense_traker-api",
        trusted_branch="feature/authentication",
        role_name="CustomECRPublisher",
        cdk_deploy_role_name="CustomCDKDeployer",
    )

    roles = template.find_resources("AWS::IAM::Role")
    assert len(roles) == 2

    _, ecr_role = _find_role_by_name(template, "CustomECRPublisher")
    _, deploy_role = _find_role_by_name(template, "CustomCDKDeployer")
    assert ecr_role is not deploy_role

    assert (
        deploy_role["Properties"]["Description"]
        == "GitHub Actions role for deploying AWS CDK infrastructure stacks"
    )
    assert deploy_role["DeletionPolicy"] == "Retain"
    assert deploy_role["UpdateReplacePolicy"] == "Retain"

    trust_policy = deploy_role["Properties"]["AssumeRolePolicyDocument"]
    statements = trust_policy["Statement"]
    assert len(statements) == 1

    statement = statements[0]
    assert statement["Effect"] == "Allow"
    assert statement["Action"] == "sts:AssumeRoleWithWebIdentity"
    assert statement["Principal"] == {
        "Federated": (
            "arn:aws:iam::123456789012:"
            "oidc-provider/token.actions.githubusercontent.com"
        )
    }

    conditions = statement["Condition"]
    assert (
        conditions["StringEquals"]["token.actions.githubusercontent.com:aud"]
        == "sts.amazonaws.com"
    )
    assert (
        conditions["StringLike"]["token.actions.githubusercontent.com:sub"]
        == "repo:vikram-interloid/expense_traker-api:"
        "ref:refs/heads/feature/authentication"
    )


def _resolve_partition_join(resource):
    assert isinstance(resource, dict)
    parts = resource["Fn::Join"][1]
    return "".join(
        "${AWS::Partition}" if part == {"Ref": "AWS::Partition"} else part
        for part in parts
    )


def test_github_actions_cdk_deploy_role_permissions():
    template = create_template(
        env=Environment(account="123456789012", region="us-east-1"),
    )

    _, deploy_role = _find_role_by_name(template, "GitHubActionsCDKDeployer")
    props = deploy_role["Properties"]

    # Must not attach AdministratorAccess or other broad managed policies.
    assert "ManagedPolicyArns" not in props

    policies = props["Policies"]
    assert len(policies) == 1
    assert policies[0]["PolicyName"] == "CDKDeployment"

    statements = policies[0]["PolicyDocument"]["Statement"]

    all_actions = set()
    for statement in statements:
        assert statement["Effect"] == "Allow"
        assert statement["Resource"] != "*"
        all_actions.update(_normalize_actions(statement))

    # Must not grant ECR publishing, IAM mutation, or wildcard permissions.
    assert not any(action.startswith("ecr:") for action in all_actions)
    assert not any(action.startswith("iam:") for action in all_actions)
    assert "*" not in all_actions

    assume_stmt = next(
        s for s in statements if s["Sid"] == "AssumeCdkBootstrapRoles"
    )
    assert _normalize_actions(assume_stmt) == {
        "sts:AssumeRole",
        "sts:TagSession",
    }
    assert {
        _resolve_partition_join(resource)
        for resource in assume_stmt["Resource"]
    } == {
        "arn:${AWS::Partition}:iam::123456789012:role/"
        "cdk-hnb659fds-deploy-role-123456789012-us-east-1",
        "arn:${AWS::Partition}:iam::123456789012:role/"
        "cdk-hnb659fds-file-publishing-role-123456789012-us-east-1",
        "arn:${AWS::Partition}:iam::123456789012:role/"
        "cdk-hnb659fds-lookup-role-123456789012-us-east-1",
    }

    ssm_stmt = next(
        s for s in statements if s["Sid"] == "ReadCdkBootstrapVersion"
    )
    assert _normalize_actions(ssm_stmt) == {
        "ssm:GetParameter",
        "ssm:GetParameters",
    }
    assert (
        _resolve_partition_join(ssm_stmt["Resource"])
        == "arn:${AWS::Partition}:ssm:us-east-1:123456789012:"
        "parameter/cdk-bootstrap/hnb659fds/version"
    )

    cfn_stmt = next(
        s for s in statements if s["Sid"] == "ReadCloudFormationStacks"
    )
    assert _normalize_actions(cfn_stmt) == {
        "cloudformation:DescribeStacks",
        "cloudformation:DescribeStackEvents",
        "cloudformation:DescribeStackResources",
        "cloudformation:GetTemplate",
    }
    assert (
        _resolve_partition_join(cfn_stmt["Resource"])
        == "arn:${AWS::Partition}:cloudformation:us-east-1:123456789012:"
        "stack/*/*"
    )


def test_reusable_cdk_deployment_role_construct_custom_qualifier():
    app = App()
    stack = Stack(
        app,
        "StandaloneStack",
        env=Environment(account="111122223333", region="eu-west-1"),
    )
    provider = iam.OpenIdConnectProvider.from_open_id_connect_provider_arn(
        stack,
        "Provider",
        "arn:aws:iam::111122223333:oidc-provider/token.actions.githubusercontent.com",
    )

    GitHubActionsCdkDeploymentRole(
        stack,
        "ReusableDeployRole",
        provider=provider,
        github_owner="org",
        github_repository="infra",
        trusted_branch="main",
        role_name="CustomBootstrapDeployer",
        bootstrap_qualifier="custom01",
    )

    template = Template.from_stack(stack)
    _, role = _find_role_by_name(template, "CustomBootstrapDeployer")
    statements = role["Properties"]["Policies"][0]["PolicyDocument"]["Statement"]

    assume_stmt = next(
        s for s in statements if s["Sid"] == "AssumeCdkBootstrapRoles"
    )
    assert {
        _resolve_partition_join(resource)
        for resource in assume_stmt["Resource"]
    } == {
        "arn:${AWS::Partition}:iam::111122223333:role/"
        "cdk-custom01-deploy-role-111122223333-eu-west-1",
        "arn:${AWS::Partition}:iam::111122223333:role/"
        "cdk-custom01-file-publishing-role-111122223333-eu-west-1",
        "arn:${AWS::Partition}:iam::111122223333:role/"
        "cdk-custom01-lookup-role-111122223333-eu-west-1",
    }

    ssm_stmt = next(
        s for s in statements if s["Sid"] == "ReadCdkBootstrapVersion"
    )
    assert (
        _resolve_partition_join(ssm_stmt["Resource"])
        == "arn:${AWS::Partition}:ssm:eu-west-1:111122223333:"
        "parameter/cdk-bootstrap/custom01/version"
    )


def test_stack_outputs():
    template = create_template()

    ecr_logical_id = next(iter(template.find_resources("AWS::ECR::Repository")))
    ecr_role_logical_id, _ = _find_role_by_name(
        template, "GitHubActionsECRPublisher"
    )
    deploy_role_logical_id, _ = _find_role_by_name(
        template, "GitHubActionsCDKDeployer"
    )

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
            "Value": {"Fn::GetAtt": [ecr_role_logical_id, "Arn"]},
            "Description": Match.any_value(),
        },
    )

    template.has_output(
        "GitHubActionsCdkDeploymentRoleArn",
        {
            "Value": {"Fn::GetAtt": [deploy_role_logical_id, "Arn"]},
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
            cdk_deploy_trust_mode="branch",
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
            cdk_deploy_trust_mode="branch",
            oidc_provider_arn=(
                "arn:aws:iam::123456789012:"
                "oidc-provider/token.actions.githubusercontent.com"
            ),
        )


def test_invalid_cdk_deploy_role_name_raises():
    app = App()

    with pytest.raises(ValueError, match="must be non-empty strings"):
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
            cdk_deploy_role_name="   ",
            cdk_deploy_trust_mode="branch",
            oidc_provider_arn=(
                "arn:aws:iam::123456789012:"
                "oidc-provider/token.actions.githubusercontent.com"
            ),
        )


def test_invalid_bootstrap_qualifier_raises():
    app = App()
    stack = Stack(app, "StandaloneStack")
    provider = iam.OpenIdConnectProvider.from_open_id_connect_provider_arn(
        stack,
        "Provider",
        "arn:aws:iam::123456789012:oidc-provider/token.actions.githubusercontent.com",
    )

    with pytest.raises(ValueError, match="bootstrap_qualifier"):
        GitHubActionsCdkDeploymentRole(
            stack,
            "ReusableDeployRole",
            provider=provider,
            github_owner="org",
            github_repository="infra",
            trusted_branch="main",
            role_name="CustomBootstrapDeployer",
            bootstrap_qualifier=" ",
        )


def test_stack_environment_trust_mode_keeps_ecr_role_branch_based():
    template = create_template(
        github_owner="OWNER",
        github_repository="REPOSITORY",
        trusted_branch="main",
        cdk_deploy_trust_mode="environment",
        cdk_deploy_trusted_environment="production",
    )

    _, ecr_role = _find_role_by_name(template, "GitHubActionsECRPublisher")
    _, deploy_role = _find_role_by_name(template, "GitHubActionsCDKDeployer")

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
        == "repo:OWNER/REPOSITORY:environment:production"
    )


def test_stack_passes_expected_trust_kwargs_to_deploy_role(monkeypatch):
    from unittest.mock import MagicMock

    import stacks.python_infrastructure_stack as stack_module

    recorded_kwargs = []
    real_cls = stack_module.GitHubActionsCdkDeploymentRole

    def spy_constructor(scope, construct_id, **kwargs):
        recorded_kwargs.append(kwargs)
        return real_cls(scope, construct_id, **kwargs)

    monkeypatch.setattr(
        stack_module,
        "GitHubActionsCdkDeploymentRole",
        MagicMock(side_effect=spy_constructor),
    )

    create_template(
        trusted_branch="main",
        cdk_deploy_trust_mode="branch",
    )
    create_template(
        trusted_branch="main",
        cdk_deploy_trust_mode="environment",
        cdk_deploy_trusted_environment="production",
    )

    branch_call, env_call = recorded_kwargs
    assert branch_call["trust_mode"] == "branch"
    assert branch_call["trusted_branch"] == "main"
    assert "trusted_environment" not in branch_call

    assert env_call["trust_mode"] == "environment"
    assert env_call["trusted_branch"] is None
    assert env_call["trusted_environment"] == "production"


@pytest.mark.parametrize(
    "invalid_mode",
    ["", "   ", "tag", "BRANCH", "Environment", 123, None],
)
def test_stack_rejects_invalid_cdk_deploy_trust_mode(invalid_mode):
    with pytest.raises(ValueError, match="Invalid cdk_deploy_trust_mode"):
        create_template(cdk_deploy_trust_mode=invalid_mode)


@pytest.mark.parametrize("conflicting_env", ["production", "", "   "])
def test_stack_rejects_trusted_environment_in_branch_mode(conflicting_env):
    with pytest.raises(
        ValueError,
        match=(
            "cdk_deploy_trusted_environment must not be provided when "
            "cdk_deploy_trust_mode is 'branch'"
        ),
    ):
        create_template(
            cdk_deploy_trust_mode="branch",
            cdk_deploy_trusted_environment=conflicting_env,
        )


@pytest.mark.parametrize("missing_env", [None, "", "   ", 123])
def test_stack_rejects_missing_or_invalid_trusted_environment_in_env_mode(
    missing_env,
):
    with pytest.raises(ValueError, match="trusted_environment"):
        create_template(
            cdk_deploy_trust_mode="environment",
            cdk_deploy_trusted_environment=missing_env,
        )


def test_stack_requires_explicit_cdk_deploy_trust_mode():
    app = App()

    with pytest.raises(TypeError, match="cdk_deploy_trust_mode"):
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
            oidc_provider_arn=(
                "arn:aws:iam::123456789012:"
                "oidc-provider/token.actions.githubusercontent.com"
            ),
        )


@pytest.mark.parametrize(
    ("trusted_branch", "expected_error"),
    [
        ("*", "wildcard"),
        ("main*", "wildcard"),
        ("main?", "wildcard"),
        (" main", "whitespace"),
        ("main ", "whitespace"),
        (" main ", "whitespace"),
    ],
)
def test_production_env_mode_rejects_wildcard_or_padded_trusted_branch(
    trusted_branch,
    expected_error,
):
    with pytest.raises(ValueError, match=expected_error):
        create_template(
            repository_name="expense-tracker-prod",
            github_owner="OWNER",
            github_repository="REPOSITORY",
            trusted_branch=trusted_branch,
            role_name="GitHubActionsECRPublisher-production",
            cdk_deploy_role_name="GitHubActionsCDKDeployer-production",
            cdk_deploy_trust_mode="environment",
            cdk_deploy_trusted_environment="production",
        )


def test_stack_rejects_direct_synthesizer_override():
    app = App()

    with pytest.raises(ValueError, match="synthesizer"):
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
            cdk_deploy_trust_mode="branch",
            bootstrap_qualifier="devh659fds",
            synthesizer=DefaultStackSynthesizer(qualifier="stgh659fds"),
            oidc_provider_arn=(
                "arn:aws:iam::123456789012:"
                "oidc-provider/token.actions.githubusercontent.com"
            ),
        )


@pytest.mark.parametrize(
    "invalid_qualifier",
    ["", " ", "DEVH659FDS", "dev-659fds", "dev*", "devh659fds1"],
)
def test_stack_rejects_invalid_bootstrap_qualifier(invalid_qualifier):
    with pytest.raises(ValueError, match="bootstrap_qualifier"):
        create_template(bootstrap_qualifier=invalid_qualifier)


def test_stack_synthesizer_and_deploy_role_share_custom_qualifier():
    app = App()
    stack = PythonInfrastructureStack(
        app,
        "TestPythonInfrastructureStack",
        repository_name="expense-tracker-dev",
        image_scan_on_push=True,
        image_tag_mutability=ecr.TagMutability.IMMUTABLE,
        max_image_count=10,
        github_owner="test-owner",
        github_repository="test-repository",
        trusted_branch="main",
        role_name="GitHubActionsECRPublisher",
        cdk_deploy_role_name="GitHubActionsCDKDeployer-development",
        cdk_deploy_trust_mode="branch",
        bootstrap_qualifier="devh659fds",
        oidc_provider_arn=(
            "arn:aws:iam::123456789012:"
            "oidc-provider/token.actions.githubusercontent.com"
        ),
        env=Environment(account="123456789012", region="us-east-1"),
    )

    cloud_assembly = app.synth()
    template = Template.from_stack(stack)
    template_dict = template.to_json()

    assert (
        template_dict["Parameters"]["BootstrapVersion"]["Default"]
        == "/cdk-bootstrap/devh659fds/version"
    )

    artifact = cloud_assembly.get_stack_artifact(
        "TestPythonInfrastructureStack"
    )
    env_props = artifact.manifest.properties
    assert (
        env_props.assume_role_arn
        == "arn:${AWS::Partition}:iam::123456789012:role/"
        "cdk-devh659fds-deploy-role-123456789012-us-east-1"
    )
    assert (
        env_props.cloud_formation_execution_role_arn
        == "arn:${AWS::Partition}:iam::123456789012:role/"
        "cdk-devh659fds-cfn-exec-role-123456789012-us-east-1"
    )
    assert (
        env_props.lookup_role.arn
        == "arn:${AWS::Partition}:iam::123456789012:role/"
        "cdk-devh659fds-lookup-role-123456789012-us-east-1"
    )
    assert env_props.stack_template_asset_object_url.startswith(
        "s3://cdk-devh659fds-assets-123456789012-us-east-1/"
    )

    assets_file = (
        cloud_assembly.directory
        + "/TestPythonInfrastructureStack.assets.json"
    )
    with open(assets_file, encoding="utf-8") as handle:
        assets_manifest = json.load(handle)

    destinations = [
        dest
        for file_asset in assets_manifest["files"].values()
        for dest in file_asset["destinations"].values()
    ]
    assert destinations
    for destination in destinations:
        assert (
            destination["bucketName"]
            == "cdk-devh659fds-assets-123456789012-us-east-1"
        )
        assert (
            destination["assumeRoleArn"]
            == "arn:${AWS::Partition}:iam::123456789012:role/"
            "cdk-devh659fds-file-publishing-role-123456789012-us-east-1"
        )

    _, deploy_role = _find_role_by_name(
        template, "GitHubActionsCDKDeployer-development"
    )
    statements = deploy_role["Properties"]["Policies"][0]["PolicyDocument"][
        "Statement"
    ]
    assume_stmt = next(
        s for s in statements if s["Sid"] == "AssumeCdkBootstrapRoles"
    )
    assert {
        _resolve_partition_join(resource)
        for resource in assume_stmt["Resource"]
    } == {
        "arn:${AWS::Partition}:iam::123456789012:role/"
        "cdk-devh659fds-deploy-role-123456789012-us-east-1",
        "arn:${AWS::Partition}:iam::123456789012:role/"
        "cdk-devh659fds-file-publishing-role-123456789012-us-east-1",
        "arn:${AWS::Partition}:iam::123456789012:role/"
        "cdk-devh659fds-lookup-role-123456789012-us-east-1",
    }

