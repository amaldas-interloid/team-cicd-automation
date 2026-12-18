import json
from pathlib import Path
from typing import Any


ALLOWED_ENVIRONMENTS = {
    "development",
    "staging",
    "production",
}

ALLOWED_TAG_MUTABILITY = {
    "IMMUTABLE",
    "MUTABLE",
}


def load_config(
    environment: str,
    config_directory: Path | None = None,
) -> dict[str, Any]:

    if environment not in ALLOWED_ENVIRONMENTS:
        raise ValueError(
            f"Invalid environment: {environment}. "
            f"Allowed environments: {', '.join(sorted(ALLOWED_ENVIRONMENTS))}"
        )

    if config_directory is None:
        config_directory = (
            Path(__file__).resolve().parent.parent / "config"
        )

    config_path = config_directory / environment / "python.json"

    if not config_path.is_file():
        raise ValueError(f"Configuration file not found: {config_path}")

    try:
        with config_path.open(encoding="utf-8") as config_file:
            config = json.load(config_file)
    except json.JSONDecodeError as error:
        raise ValueError(
            f"Invalid JSON configuration: {config_path}"
        ) from error
    except OSError as error:
        raise ValueError(
            f"Unable to read configuration file: {config_path}"
        ) from error

    if not isinstance(config, dict):
        raise ValueError("Configuration must be a JSON object")

    if config.get("environment") != environment:
        raise ValueError(
            f"Environment mismatch in configuration: expected {environment}"
        )

    ecr_config = config.get("ecr")

    if not isinstance(ecr_config, dict):
        raise ValueError("ecr must be a JSON object")

    repository_name = ecr_config.get("repository_name")

    if not isinstance(repository_name, str) or not repository_name.strip():
        raise ValueError("ecr.repository_name must be a non-empty string")

    image_scan_on_push = ecr_config.get("image_scan_on_push")

    if not isinstance(image_scan_on_push, bool):
        raise ValueError("ecr.image_scan_on_push must be a boolean")

    image_tag_mutability = ecr_config.get("image_tag_mutability")

    if (
        not isinstance(image_tag_mutability, str)
        or image_tag_mutability not in ALLOWED_TAG_MUTABILITY
    ):
        raise ValueError(
            "ecr.image_tag_mutability must be either "
            "'IMMUTABLE' or 'MUTABLE'"
        )

    max_image_count = ecr_config.get("max_image_count")

    if (
        not isinstance(max_image_count, int)
        or isinstance(max_image_count, bool)
        or max_image_count <= 0
    ):
        raise ValueError("ecr.max_image_count must be a positive integer")

    github_actions_config = config.get("github_actions")

    if not isinstance(github_actions_config, dict):
        raise ValueError("github_actions must be a JSON object")

    role_name = github_actions_config.get("role_name")

    if not isinstance(role_name, str) or not role_name.strip():
        raise ValueError(
            "github_actions.role_name must be a non-empty string"
        )

    cdk_deploy_role_name = github_actions_config.get("cdk_deploy_role_name")

    if (
        not isinstance(cdk_deploy_role_name, str)
        or not cdk_deploy_role_name.strip()
    ):
        raise ValueError(
            "github_actions.cdk_deploy_role_name must be a non-empty string"
        )

    return config