from aws_cdk import aws_ecr as ecr
from aws_cdk import aws_iam as iam
from constructs import Construct
from aws_cdk import RemovalPolicy

class GitHubOidcProvider(Construct):

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
    ) -> None:
        super().__init__(scope, construct_id)

        self.provider = iam.OpenIdConnectProvider(
            self,
            "Provider",
            url="https://token.actions.githubusercontent.com",
            client_ids=["sts.amazonaws.com"],
        )


class GitHubActionsRole(Construct):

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

        values = (
            github_owner,
            github_repository,
            trusted_branch,
            role_name,
        )

        if not all(isinstance(value, str) and value.strip() for value in values):
            raise ValueError(
                "GitHub owner, repository, branch, and role name "
                "must be non-empty strings"
            )

        github_subject = (
            f"repo:{github_owner}/{github_repository}:"
            f"ref:refs/heads/{trusted_branch}"
        )

        github_principal = iam.OpenIdConnectPrincipal(provider).with_conditions(
            {
                "StringEquals": {
                    "token.actions.githubusercontent.com:aud": "sts.amazonaws.com",
                },
                "StringLike": {
                    "token.actions.githubusercontent.com:sub": github_subject,
                },
            }
        )

        self.role = iam.Role(
            self,
            "Role",
            role_name=role_name,
            description=(
                "GitHub Actions role for publishing Expense Tracker images to ECR"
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