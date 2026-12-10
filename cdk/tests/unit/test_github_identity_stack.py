
from aws_cdk import App
from aws_cdk.assertions import Template

from stacks.github_identity_stack import GitHubIdentityStack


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
