from aws_cdk import (
    CfnOutput,
    DefaultStackSynthesizer,
    Stack,
    aws_ecr as ecr,
    aws_iam as iam,
)
from constructs import Construct

from config_loader import validate_bootstrap_qualifier
from infra_constructs.ecr import EcrRepository
from infra_constructs.github_oidc import (
    ALLOWED_TRUST_MODES,
    TRUST_MODE_BRANCH,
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
        cdk_deploy_trust_mode: str,
        cdk_deploy_trusted_environment: str | None = None,
        bootstrap_qualifier: str = DefaultStackSynthesizer.DEFAULT_QUALIFIER,
        oidc_provider_arn: str,
        **kwargs,
    ) -> None:
        validate_bootstrap_qualifier(bootstrap_qualifier)
        if "synthesizer" in kwargs:
            raise ValueError(
                "synthesizer must not be provided directly; configure "
                "bootstrap_qualifier instead"
            )

        super().__init__(
            scope,
            construct_id,
            synthesizer=DefaultStackSynthesizer(qualifier=bootstrap_qualifier),
            **kwargs,
        )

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

        if (
            not isinstance(cdk_deploy_trust_mode, str)
            or cdk_deploy_trust_mode not in ALLOWED_TRUST_MODES
        ):
            raise ValueError(
                f"Invalid cdk_deploy_trust_mode: {cdk_deploy_trust_mode!r}. "
                "Allowed trust modes: "
                f"{', '.join(sorted(ALLOWED_TRUST_MODES))}"
            )

        cdk_deploy_role_kwargs = {
            "provider": self.oidc_provider,
            "github_owner": github_owner,
            "github_repository": github_repository,
            "role_name": cdk_deploy_role_name,
            "trust_mode": cdk_deploy_trust_mode,
            "bootstrap_qualifier": bootstrap_qualifier,
        }

        if cdk_deploy_trust_mode == TRUST_MODE_BRANCH:
            if cdk_deploy_trusted_environment is not None:
                raise ValueError(
                    "cdk_deploy_trusted_environment must not be provided "
                    "when cdk_deploy_trust_mode is 'branch'"
                )
            cdk_deploy_role_kwargs["trusted_branch"] = trusted_branch
        else:
            cdk_deploy_role_kwargs["trusted_branch"] = None
            cdk_deploy_role_kwargs["trusted_environment"] = (
                cdk_deploy_trusted_environment
            )

        self.github_actions_cdk_deploy_role = GitHubActionsCdkDeploymentRole(
            self,
            "GitHubActionsCdkDeploymentRole",
            **cdk_deploy_role_kwargs,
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


