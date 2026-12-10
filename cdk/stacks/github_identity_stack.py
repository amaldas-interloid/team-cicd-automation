from aws_cdk import RemovalPolicy, Stack, aws_iam as iam
from constructs import Construct


class GitHubIdentityStack(Stack):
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

        self.oidc_provider.apply_removal_policy(
              RemovalPolicy.RETAIN
        )

        self.provider_arn = self.oidc_provider.attr_arn
