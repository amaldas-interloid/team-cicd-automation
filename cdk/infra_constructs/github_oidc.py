from aws_cdk import (
    DefaultStackSynthesizer,
    RemovalPolicy,
    Stack,
    aws_ecr as ecr,
    aws_iam as iam,
)
from constructs import Construct

TRUST_MODE_BRANCH = "branch"
TRUST_MODE_ENVIRONMENT = "environment"
ALLOWED_TRUST_MODES = frozenset(
    {
        TRUST_MODE_BRANCH,
        TRUST_MODE_ENVIRONMENT,
    }
)


def _build_github_oidc_principal(
    provider: iam.IOpenIdConnectProvider,
    *,
    github_owner: str,
    github_repository: str,
    role_name: str,
    trust_mode: str = TRUST_MODE_BRANCH,
    trusted_branch: str | None = None,
    trusted_environment: str | None = None,
    strict_validation: bool = False,
) -> iam.PrincipalBase:
    """Validate inputs and construct a scoped GitHub OIDC principal."""
    if not isinstance(trust_mode, str) or trust_mode not in ALLOWED_TRUST_MODES:
        raise ValueError(
            f"Invalid trust_mode: {trust_mode!r}. "
            f"Allowed trust modes: {', '.join(sorted(ALLOWED_TRUST_MODES))}"
        )

    base_fields = {
        "github_owner": github_owner,
        "github_repository": github_repository,
        "role_name": role_name,
    }
    if not all(
        isinstance(value, str) and value.strip()
        for value in base_fields.values()
    ):
        raise ValueError(
            "GitHub owner, repository, and role name "
            "must be non-empty strings"
        )

    if trust_mode == TRUST_MODE_BRANCH:
        if trusted_environment is not None:
            raise ValueError(
                "trusted_environment must not be provided when "
                "trust_mode is 'branch'"
            )
        if not isinstance(trusted_branch, str) or not trusted_branch.strip():
            raise ValueError(
                "GitHub owner, repository, trusted_branch, and role name "
                "must be non-empty strings"
            )
        subject_suffix = f"ref:refs/heads/{trusted_branch}"
        subject_fields = {
            "github_owner": github_owner,
            "github_repository": github_repository,
            "trusted_branch": trusted_branch,
        }
    else:
        if trusted_branch is not None:
            raise ValueError(
                "trusted_branch must not be provided when "
                "trust_mode is 'environment'"
            )
        if (
            not isinstance(trusted_environment, str)
            or not trusted_environment.strip()
        ):
            raise ValueError(
                "trusted_environment must be a non-empty string when "
                "trust_mode is 'environment'"
            )
        subject_suffix = f"environment:{trusted_environment}"
        subject_fields = {
            "github_owner": github_owner,
            "github_repository": github_repository,
            "trusted_environment": trusted_environment,
        }

    if strict_validation:
        if role_name != role_name.strip():
            raise ValueError(
                "role_name must not have leading or trailing whitespace"
            )
        for field_name, field_value in subject_fields.items():
            if field_value != field_value.strip():
                raise ValueError(
                    f"{field_name} must not have leading or trailing "
                    "whitespace"
                )
            if "*" in field_value or "?" in field_value:
                raise ValueError(
                    f"{field_name} must not contain wildcard characters "
                    "('*' or '?')"
                )

    github_subject = (
        f"repo:{github_owner}/{github_repository}:{subject_suffix}"
    )

    return iam.OpenIdConnectPrincipal(provider).with_conditions(
        {
            "StringEquals": {
                "token.actions.githubusercontent.com:aud": "sts.amazonaws.com",
            },
            "StringLike": {
                "token.actions.githubusercontent.com:sub": github_subject,
            },
        }
    )

    
class GitHubActionsRole(Construct):
    """IAM role assumed by GitHub Actions via OIDC to publish images to ECR."""

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        *,
        provider: iam.IOpenIdConnectProvider,
        ecr_repository: ecr.IRepository,
        github_owner: str,
        github_repository: str,
        trusted_branch: str,
        role_name: str,
    ) -> None:
        super().__init__(scope, construct_id)

        github_principal = _build_github_oidc_principal(
            provider,
            github_owner=github_owner,
            github_repository=github_repository,
            trusted_branch=trusted_branch,
            role_name=role_name,
            strict_validation=True,
        )

        self.role = iam.Role(
            self,
            "Role",
            role_name=role_name,
            description=(
                "GitHub Actions role for publishing container images to ECR"
            ),
            assumed_by=github_principal,
            inline_policies={
                "ECRImagePublishing": iam.PolicyDocument(
                    statements=[
                        iam.PolicyStatement(
                            actions=["ecr:GetAuthorizationToken"],
                            resources=["*"],
                        ),
                        iam.PolicyStatement(
                            actions=[
                                "ecr:BatchCheckLayerAvailability",
                                "ecr:InitiateLayerUpload",
                                "ecr:UploadLayerPart",
                                "ecr:CompleteLayerUpload",
                                "ecr:PutImage",
                                "ecr:BatchGetImage",
                            ],
                            resources=[ecr_repository.repository_arn],
                        ),
                    ]
                )
            },
        )

        self.role.apply_removal_policy(RemovalPolicy.RETAIN)


class GitHubActionsCdkDeploymentRole(Construct):
    """IAM role assumed by GitHub Actions via OIDC to deploy CDK stacks."""

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        *,
        provider: iam.IOpenIdConnectProvider,
        github_owner: str,
        github_repository: str,
        role_name: str,
        trust_mode: str = TRUST_MODE_BRANCH,
        trusted_branch: str | None = None,
        trusted_environment: str | None = None,
        bootstrap_qualifier: str = DefaultStackSynthesizer.DEFAULT_QUALIFIER,
    ) -> None:
        super().__init__(scope, construct_id)

        if (
            not isinstance(bootstrap_qualifier, str)
            or not bootstrap_qualifier.strip()
        ):
            raise ValueError("bootstrap_qualifier must be a non-empty string")
        if bootstrap_qualifier != bootstrap_qualifier.strip():
            raise ValueError(
                "bootstrap_qualifier must not have leading or trailing "
                "whitespace"
            )

        github_principal = _build_github_oidc_principal(
            provider,
            github_owner=github_owner,
            github_repository=github_repository,
            role_name=role_name,
            trust_mode=trust_mode,
            trusted_branch=trusted_branch,
            trusted_environment=trusted_environment,
            strict_validation=True,
        )

        stack = Stack.of(self)
        # CDK v2 DefaultStackSynthesizer delegates CloudFormation deployments
        # and asset uploads to dedicated bootstrap roles; image-publishing-role
        # is excluded so this role cannot publish container images.
        bootstrap_role_arns = [
            (
                f"arn:{stack.partition}:iam::{stack.account}:role/"
                f"cdk-{bootstrap_qualifier}-{role_type}-"
                f"{stack.account}-{stack.region}"
            )
            for role_type in (
                "deploy-role",
                "file-publishing-role",
                "lookup-role",
            )
        ]
        bootstrap_version_ssm_arn = (
            f"arn:{stack.partition}:ssm:{stack.region}:{stack.account}:"
            f"parameter/cdk-bootstrap/{bootstrap_qualifier}/version"
        )
        cloudformation_stack_arn = (
            f"arn:{stack.partition}:cloudformation:{stack.region}:"
            f"{stack.account}:stack/*/*"
        )

        self.role = iam.Role(
            self,
            "Role",
            role_name=role_name,
            description=(
                "GitHub Actions role for deploying AWS CDK infrastructure stacks"
            ),
            assumed_by=github_principal,
            inline_policies={
                "CDKDeployment": iam.PolicyDocument(
                    statements=[
                        iam.PolicyStatement(
                            sid="AssumeCdkBootstrapRoles",
                            actions=[
                                "sts:AssumeRole",
                                "sts:TagSession",
                            ],
                            resources=bootstrap_role_arns,
                        ),
                        iam.PolicyStatement(
                            sid="ReadCdkBootstrapVersion",
                            actions=[
                                "ssm:GetParameter",
                                "ssm:GetParameters",
                            ],
                            resources=[bootstrap_version_ssm_arn],
                        ),
                        iam.PolicyStatement(
                            sid="ReadCloudFormationStacks",
                            actions=[
                                "cloudformation:DescribeStacks",
                                "cloudformation:DescribeStackEvents",
                                "cloudformation:DescribeStackResources",
                                "cloudformation:GetTemplate",
                            ],
                            resources=[cloudformation_stack_arn],
                        ),
                    ]
                )
            },
        )

        self.role.apply_removal_policy(RemovalPolicy.RETAIN)