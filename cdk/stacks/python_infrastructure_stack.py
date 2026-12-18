from aws_cdk import CfnOutput, Stack, aws_ecr as ecr, aws_iam as iam
from constructs import Construct

from infra_constructs.ecr import EcrRepository
from infra_constructs.github_oidc import (
    GitHubActionsCdkDeploymentRole,
    GitHubActionsRole,
)


class PythonInfrastructureStack(Stack):
    """Stack provisioning an environment ECR repository and GitHub OIDC roles."""

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        *,
        repository_name: str,
        image_scan_on_push: bool,
        image_tag_mutability: ecr.TagMutability,
        max_image_count: int,
        github_owner: str,
        github_repository: str,
        trusted_branch: str,
        role_name: str,
        cdk_deploy_role_name: str = "GitHubActionsCDKDeployer",
        oidc_provider_arn: str,
        **kwargs,
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        if not isinstance(oidc_provider_arn, str) or not oidc_provider_arn.strip():
            raise ValueError("oidc_provider_arn must be a non-empty string")

        self.ecr_repository = EcrRepository(
            self,
            "PythonApplicationECR",
            repository_name=repository_name,
            image_scan_on_push=image_scan_on_push,
            image_tag_mutability=image_tag_mutability,
            max_image_count=max_image_count,
        )

        # Reference the shared GitHub OIDC provider.
        self.oidc_provider = (
            iam.OpenIdConnectProvider
            .from_open_id_connect_provider_arn(
                self,
                "GitHubOidcProvider",
                oidc_provider_arn,
            )
        )

        self.github_actions_role = GitHubActionsRole(
            self,
            "GitHubActionsRole",
            provider=self.oidc_provider,
            ecr_repository=self.ecr_repository.repository,
            github_owner=github_owner,
            github_repository=github_repository,
            trusted_branch=trusted_branch,
            role_name=role_name,
        )

        self.github_actions_cdk_deploy_role = GitHubActionsCdkDeploymentRole(
            self,
            "GitHubActionsCdkDeploymentRole",
            provider=self.oidc_provider,
            github_owner=github_owner,
            github_repository=github_repository,
            trusted_branch=trusted_branch,
            role_name=cdk_deploy_role_name,
        )

        CfnOutput(
            self,
            "EcrRepositoryName",
            value=self.ecr_repository.repository.repository_name,
            description="Name of the ECR repository",
        )

        CfnOutput(
            self,
            "EcrRepositoryUri",
            value=self.ecr_repository.repository.repository_uri,
            description="URI of the ECR repository",
        )

        CfnOutput(
            self,
            "GitHubActionsRoleArn",
            value=self.github_actions_role.role.role_arn,
            description="ARN of the GitHub Actions IAM role",
        )

        CfnOutput(
            self,
            "GitHubActionsCdkDeploymentRoleArn",
            value=self.github_actions_cdk_deploy_role.role.role_arn,
            description="ARN of the GitHub Actions CDK deployment IAM role",
        )


