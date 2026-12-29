import json
import re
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

TRUST_MODE_BRANCH = "branch"
TRUST_MODE_ENVIRONMENT = "environment"
ALLOWED_TRUST_MODES = {
    TRUST_MODE_BRANCH,
    TRUST_MODE_ENVIRONMENT,
}

MAX_BOOTSTRAP_QUALIFIER_LENGTH = 10
BOOTSTRAP_QUALIFIER_PATTERN = re.compile(
    rf"\A[a-z0-9]{{1,{MAX_BOOTSTRAP_QUALIFIER_LENGTH}}}\Z"
)


def validate_bootstrap_qualifier(qualifier: Any) -> str:
    """Validate an AWS CDK bootstrap qualifier strictly."""
    if not isinstance(qualifier, str) or not qualifier.strip():
        raise ValueError("bootstrap_qualifier must be a non-empty string")
    if qualifier != qualifier.strip():
        raise ValueError(
            "bootstrap_qualifier must not have leading or trailing whitespace"
        )
    if any(character.isspace() for character in qualifier):
        raise ValueError("bootstrap_qualifier must not contain whitespace")
    if "*" in qualifier or "?" in qualifier:
        raise ValueError(
            "bootstrap_qualifier must not contain wildcard characters "
            "('*' or '?')"
        )
    if len(qualifier) > MAX_BOOTSTRAP_QUALIFIER_LENGTH:
        raise ValueError(
            "bootstrap_qualifier must be at most "
            f"{MAX_BOOTSTRAP_QUALIFIER_LENGTH} characters long"
        )
    if not BOOTSTRAP_QUALIFIER_PATTERN.fullmatch(qualifier):
        raise ValueError(
            "bootstrap_qualifier must contain only lowercase alphanumeric "
            "characters (a-z, 0-9)"
        )
    return qualifier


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

    validate_bootstrap_qualifier(config.get("bootstrap_qualifier"))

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

    cdk_deploy_trust_mode = github_actions_config.get("cdk_deploy_trust_mode")

    if (
        not isinstance(cdk_deploy_trust_mode, str)
        or cdk_deploy_trust_mode not in ALLOWED_TRUST_MODES
    ):
        raise ValueError(
            "github_actions.cdk_deploy_trust_mode must be either "
            "'branch' or 'environment'"
        )

    if (
        environment == "production"
        and cdk_deploy_trust_mode != TRUST_MODE_ENVIRONMENT
    ):
        raise ValueError(
            "github_actions.cdk_deploy_trust_mode must be 'environment' "
            "for production"
        )

    if (
        environment in {"development", "staging"}
        and cdk_deploy_trust_mode != TRUST_MODE_BRANCH
    ):
        raise ValueError(
            "github_actions.cdk_deploy_trust_mode must be 'branch' "
            f"for {environment}"
        )

    has_trusted_environment = (
        "cdk_deploy_trusted_environment" in github_actions_config
    )
    cdk_deploy_trusted_environment = github_actions_config.get(
        "cdk_deploy_trusted_environment"
    )

    if cdk_deploy_trust_mode == TRUST_MODE_ENVIRONMENT:
        if (
            not isinstance(cdk_deploy_trusted_environment, str)
            or not cdk_deploy_trusted_environment.strip()
        ):
            raise ValueError(
                "github_actions.cdk_deploy_trusted_environment must be a "
                "non-empty string when cdk_deploy_trust_mode is 'environment'"
            )
        if (
            cdk_deploy_trusted_environment
            != cdk_deploy_trusted_environment.strip()
        ):
            raise ValueError(
                "github_actions.cdk_deploy_trusted_environment must not have "
                "leading or trailing whitespace"
            )
        if (
            "*" in cdk_deploy_trusted_environment
            or "?" in cdk_deploy_trusted_environment
        ):
            raise ValueError(
                "github_actions.cdk_deploy_trusted_environment must not "
                "contain wildcard characters ('*' or '?')"
            )
    elif has_trusted_environment:
        raise ValueError(
            "github_actions.cdk_deploy_trusted_environment must not be "
            "provided when cdk_deploy_trust_mode is 'branch'"
        )

    return config