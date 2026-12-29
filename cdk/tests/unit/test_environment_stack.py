import json

import pytest

from aws_cdk import App, Environment, aws_ecr as ecr
from aws_cdk.assertions import Template

from config_loader import load_config
from stacks.python_infrastructure_stack import (
    PythonInfrastructureStack,
)


def _resolve_partition_join(resource):
    assert isinstance(resource, dict)
    parts = resource["Fn::Join"][1]
    return "".join(
        "${AWS::Partition}" if part == {"Ref": "AWS::Partition"} else part
        for part in parts
    )


def _find_role_by_name(template: Template, role_name: str):
    roles = template.find_resources("AWS::IAM::Role")
    return next(
        resource
        for resource in roles.values()
        if resource["Properties"].get("RoleName") == role_name
    )


@pytest.mark.parametrize(
    (
        "environment",
        "expected_repository",
        "expected_qualifier",
        "expected_deploy_sub",
    ),
    [
        (
            "development",
            "expense-tracker-dev",
            "devh659fds",
            "repo:OWNER/REPOSITORY:ref:refs/heads/main",
        ),
        (
            "staging",
            "expense-tracker-staging",
            "stgh659fds",
            "repo:OWNER/REPOSITORY:ref:refs/heads/main",
        ),
        (
            "production",
            "expense-tracker-prod",
            "prdh659fds",
            "repo:OWNER/REPOSITORY:environment:production",
        ),
    ],
)
def test_environment_creates_correct_stack(
    environment,
    expected_repository,
    expected_qualifier,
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
        bootstrap_qualifier=config["bootstrap_qualifier"],
        oidc_provider_arn=(
            "arn:aws:iam::123456789012:"
            "oidc-provider/token.actions.githubusercontent.com"
        ),
        env=Environment(account="123456789012", region="us-east-1"),
    )

    assert stack.node.id == stack_id

    cloud_assembly = app.synth()
    template = Template.from_stack(stack)
    template_dict = template.to_json()

    assert (
        template_dict["Parameters"]["BootstrapVersion"]["Default"]
        == f"/cdk-bootstrap/{expected_qualifier}/version"
    )

    artifact = cloud_assembly.get_stack_artifact(stack_id)
    env_props = artifact.manifest.properties
    assert (
        env_props.assume_role_arn
        == "arn:${AWS::Partition}:iam::123456789012:role/"
        f"cdk-{expected_qualifier}-deploy-role-123456789012-us-east-1"
    )
    assert (
        env_props.cloud_formation_execution_role_arn
        == "arn:${AWS::Partition}:iam::123456789012:role/"
        f"cdk-{expected_qualifier}-cfn-exec-role-123456789012-us-east-1"
    )
    assert (
        env_props.bootstrap_stack_version_ssm_parameter
        == f"/cdk-bootstrap/{expected_qualifier}/version"
    )
    assert (
        env_props.lookup_role.arn
        == "arn:${AWS::Partition}:iam::123456789012:role/"
        f"cdk-{expected_qualifier}-lookup-role-123456789012-us-east-1"
    )
    assert env_props.stack_template_asset_object_url.startswith(
        f"s3://cdk-{expected_qualifier}-assets-123456789012-us-east-1/"
    )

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

    serialized_deploy_role = json.dumps(deploy_role)
    assert "hnb659fds" not in serialized_deploy_role
    for other_qualifier in {"devh659fds", "stgh659fds", "prdh659fds"} - {
        expected_qualifier
    }:
        assert other_qualifier not in serialized_deploy_role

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
        f"cdk-{expected_qualifier}-deploy-role-123456789012-us-east-1",
        "arn:${AWS::Partition}:iam::123456789012:role/"
        f"cdk-{expected_qualifier}-file-publishing-role-123456789012-us-east-1",
        "arn:${AWS::Partition}:iam::123456789012:role/"
        f"cdk-{expected_qualifier}-lookup-role-123456789012-us-east-1",
    }
    ssm_stmt = next(
        s for s in statements if s["Sid"] == "ReadCdkBootstrapVersion"
    )
    assert (
        _resolve_partition_join(ssm_stmt["Resource"])
        == "arn:${AWS::Partition}:ssm:us-east-1:123456789012:"
        f"parameter/cdk-bootstrap/{expected_qualifier}/version"
    )
