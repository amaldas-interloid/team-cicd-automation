import os

import aws_cdk as cdk

from infrastructure_config import load_infrastructure_config
from stacks.github_identity_stack import GitHubIdentityStack
from stacks.python_infrastructure_stack import (
    PythonInfrastructureStack,
)

app = cdk.App()

config = load_infrastructure_config(app)

env = cdk.Environment(
    account=os.getenv("CDK_DEFAULT_ACCOUNT"),
    region=os.getenv("CDK_DEFAULT_REGION"),
)

github_identity_stack = GitHubIdentityStack(
    app,
    "GitHubIdentityStack",
    env=env,
)

python_stack = PythonInfrastructureStack(
    app,
    f"PythonInfrastructureStack-{config.environment}",
    oidc_provider_arn=github_identity_stack.provider_arn,
    env=env,
    **config.stack_properties,
)

python_stack.add_stack_dependency(github_identity_stack)

app.synth()



