import json

from aws_cdk import App
from aws_cdk.assertions import Template

from stacks.python_infrastructure_stack import PythonInfrastructureStack


def create_template():
    app = App()

    stack = PythonInfrastructureStack(
        app,
        "TestPythonInfrastructureStack",
        repository_name="expense-tracker-test",
    )

    return Template.from_stack(stack)


def test_ecr_repository_configuration():
    template = create_template()

    template.has_resource_properties(
        "AWS::ECR::Repository",
        {
            "RepositoryName": "expense-tracker-test",
            "ImageScanningConfiguration": {
                "ScanOnPush": True,
            },
            "ImageTagMutability": "IMMUTABLE",
        },
    )


def test_ecr_lifecycle_policy():
    template = create_template()

    resources = template.find_resources("AWS::ECR::Repository")
    repository = next(iter(resources.values()))

    lifecycle_policy = json.loads(
        repository["Properties"]["LifecyclePolicy"]["LifecyclePolicyText"]
    )

    rule = lifecycle_policy["rules"][0]

    assert rule["selection"]["countNumber"] == 10
    assert rule["selection"]["countType"] == "imageCountMoreThan"


def test_ecr_repository_retention():
    template = create_template()

    resources = template.find_resources("AWS::ECR::Repository")
    repository = next(iter(resources.values()))

    assert repository["DeletionPolicy"] == "Retain"
    assert repository["UpdateReplacePolicy"] == "Retain"
