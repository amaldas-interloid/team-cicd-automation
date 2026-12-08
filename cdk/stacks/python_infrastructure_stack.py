
from aws_cdk import Stack
from constructs import Construct

from infra_constructs.ecr import EcrRepository


class PythonInfrastructureStack(Stack):

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        *,
        repository_name: str,
        **kwargs,
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        self.ecr_repository = EcrRepository(
            self,
            "PythonApplicationECR",
            repository_name=repository_name,
        )
