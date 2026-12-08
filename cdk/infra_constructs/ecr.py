
from aws_cdk import RemovalPolicy, aws_ecr as ecr
from constructs import Construct


class EcrRepository(Construct):

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        *,
        repository_name: str,
    ) -> None:
        super().__init__(scope, construct_id)

        self.repository = ecr.Repository(
            self,
            "Repository",
            repository_name=repository_name,
            image_scan_on_push=True,
            image_tag_mutability=ecr.TagMutability.IMMUTABLE,
            removal_policy=RemovalPolicy.RETAIN,
        )

        self.repository.add_lifecycle_rule(
            description="Retain the 10 most recently pushed images",
            max_image_count=10,
            rule_priority=1,
            tag_status=ecr.TagStatus.ANY,
        )
