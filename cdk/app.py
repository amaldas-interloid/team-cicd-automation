import aws_cdk as cdk

from config_loader import load_config
from stacks.python_infrastructure_stack import (
    PythonInfrastructureStack,
)

app = cdk.App()

environment = app.node.try_get_context("environment") or "development"

config = load_config(environment)

PythonInfrastructureStack(
    app,
    f"PythonInfrastructureStack-{environment}",
    repository_name=config["repository_name"],
)

app.synth()

