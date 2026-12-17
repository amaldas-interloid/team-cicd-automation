from aws_cdk import CfnOutput, RemovalPolicy, Stack, aws_iam as iam
from constructs import Construct


class GitHubIdentityStack(Stack):
    """Stack provisioning the shared GitHub Actions OIDC identity provider."""

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        self.oidc_provider = iam.CfnOIDCProvider(
            self,
            "GitHubOidcProvider",
            url="https://token.actions.githubusercontent.com",
            client_id_list=["sts.amazonaws.com"],
            thumbprint_list=[
                "ab9d0263244dd0326eb67015705a667e79cfe998"
            ],
        )

        self.oidc_provider.apply_removal_policy(RemovalPolicy.RETAIN)

        self.provider_arn = self.oidc_provider.attr_arn

        CfnOutput(
            self,
            "GitHubOidcProviderArn",
            value=self.provider_arn,
            description="ARN of the shared GitHub Actions OIDC provider",
        )
