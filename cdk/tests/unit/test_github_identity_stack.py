from aws_cdk import App
from aws_cdk.assertions import Match, Template

import infra_constructs.github_oidc as github_oidc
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


def test_github_oidc_provider_retention():
    app = App()
    stack = GitHubIdentityStack(app, "TestGitHubIdentityStack")
    template = Template.from_stack(stack)

    resources = template.find_resources("AWS::IAM::OIDCProvider")
    provider = next(iter(resources.values()))

    assert provider["DeletionPolicy"] == "Retain"
    assert provider["UpdateReplacePolicy"] == "Retain"


def test_github_oidc_provider_arn_output():
    app = App()
    stack = GitHubIdentityStack(app, "TestGitHubIdentityStack")
    template = Template.from_stack(stack)

    template.has_output(
        "GitHubOidcProviderArn",
        {
            "Value": {
                "Fn::GetAtt": [
                    "GitHubOidcProvider",
                    "Arn",
                ]
            },
            "Description": Match.any_value(),
        },
    )


def test_duplicate_oidc_provider_construct_removed():
    assert not hasattr(github_oidc, "GitHubOidcProvider")
