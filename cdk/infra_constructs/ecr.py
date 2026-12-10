from aws_cdk import RemovalPolicy, aws_ecr as ecr
from constructs import Construct


class EcrRepository(Construct):

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        *,
        repository_name: str,
        image_scan_on_push: bool,
        image_tag_mutability: ecr.TagMutability,
        max_image_count: int,
    ) -> None:
        super().__init__(scope, construct_id)

        self.repository = ecr.Repository(
            self,
            "Repository",
            repository_name=repository_name,
            image_scan_on_push=image_scan_on_push,
            image_tag_mutability=image_tag_mutability,
            removal_policy=RemovalPolicy.RETAIN,
        )

        self.repository.add_lifecycle_rule(
            description=f"Retain the {max_image_count} most recently pushed images",
            max_image_count=max_image_count,
            rule_priority=1,
            tag_status=ecr.TagStatus.ANY,
        )
