import json

import pytest

from config_loader import load_config


def create_config(config_directory, environment, config):
    """Create a temporary environment configuration."""

    environment_directory = config_directory / environment
    environment_directory.mkdir(parents=True)

    config_path = environment_directory / "python.json"

    if isinstance(config, str):
        config_path.write_text(config, encoding="utf-8")
    else:
        config_path.write_text(
            json.dumps(config),
            encoding="utf-8",
        )

    return config_path


@pytest.mark.parametrize(
    ("environment", "repository_name"),
    [
        ("development", "expense-tracker-dev"),
        ("staging", "expense-tracker-staging"),
        ("production", "expense-tracker-prod"),
    ],
)
def test_load_valid_config(tmp_path, environment, repository_name):
    config = {
        "environment": environment,
        "ecr": {
            "repository_name": repository_name,
            "image_scan_on_push": True,
            "image_tag_mutability": "IMMUTABLE",
            "max_image_count": 10,
        },
        "github_actions": {
            "role_name": "GitHubActionsECRPublisher",
            "cdk_deploy_role_name": f"GitHubActionsCDKDeployer-{environment}",
        },
    }

    create_config(tmp_path, environment, config)

    result = load_config(environment, tmp_path)

    assert result["environment"] == environment
    assert result["ecr"]["repository_name"] == repository_name
    assert (
        result["github_actions"]["cdk_deploy_role_name"]
        == f"GitHubActionsCDKDeployer-{environment}"
    )


def test_invalid_environment():
    with pytest.raises(ValueError, match="Invalid environment"):
        load_config("testing")


def test_missing_config_file(tmp_path):
    with pytest.raises(ValueError, match="Configuration file not found"):
        load_config("development", tmp_path)


def test_invalid_json(tmp_path):
    create_config(
        tmp_path,
        "development",
        '{"environment": "development",',
    )

    with pytest.raises(ValueError, match="Invalid JSON"):
        load_config("development", tmp_path)


def test_environment_mismatch(tmp_path):
    config = {
        "environment": "staging",
        "ecr": {},
    }

    create_config(tmp_path, "development", config)

    with pytest.raises(ValueError, match="Environment mismatch"):
        load_config("development", tmp_path)


def test_missing_ecr_configuration(tmp_path):
    config = {"environment": "development"}

    create_config(tmp_path, "development", config)

    with pytest.raises(ValueError, match="ecr must be a JSON object"):
        load_config("development", tmp_path)


@pytest.mark.parametrize(
    ("field", "value", "error_message"),
    [
        ("repository_name", "", "repository_name"),
        ("repository_name", 123, "repository_name"),
        ("image_scan_on_push", "true", "image_scan_on_push"),
        ("image_tag_mutability", "INVALID", "image_tag_mutability"),
        ("image_tag_mutability", [], "image_tag_mutability"),
        ("max_image_count", 0, "max_image_count"),
        ("max_image_count", -1, "max_image_count"),
        ("max_image_count", True, "max_image_count"),

    ],
)
def test_invalid_ecr_configuration(
    tmp_path,
    field,
    value,
    error_message,
):
    ecr_config = {
        "repository_name": "expense-tracker-dev",
        "image_scan_on_push": True,
        "image_tag_mutability": "IMMUTABLE",
        "max_image_count": 10,
    }

    ecr_config[field] = value

    config = {
        "environment": "development",
        "ecr": ecr_config,
    }

    create_config(tmp_path, "development", config)

    with pytest.raises(ValueError, match=error_message):
        load_config("development", tmp_path)


@pytest.mark.parametrize(
    ("field", "value", "error_message"),
    [
        ("role_name", "", "github_actions.role_name"),
        ("role_name", "   ", "github_actions.role_name"),
        ("role_name", 123, "github_actions.role_name"),
        ("cdk_deploy_role_name", "", "github_actions.cdk_deploy_role_name"),
        ("cdk_deploy_role_name", "   ", "github_actions.cdk_deploy_role_name"),
        ("cdk_deploy_role_name", None, "github_actions.cdk_deploy_role_name"),
    ],
)
def test_invalid_github_actions_configuration(
    tmp_path,
    field,
    value,
    error_message,
):
    github_actions_config = {
        "role_name": "GitHubActionsECRPublisher",
        "cdk_deploy_role_name": "GitHubActionsCDKDeployer-development",
    }
    if value is None:
        github_actions_config.pop(field)
    else:
        github_actions_config[field] = value

    config = {
        "environment": "development",
        "ecr": {
            "repository_name": "expense-tracker-dev",
            "image_scan_on_push": True,
            "image_tag_mutability": "IMMUTABLE",
            "max_image_count": 10,
        },
        "github_actions": github_actions_config,
    }

    create_config(tmp_path, "development", config)

    with pytest.raises(ValueError, match=error_message):
        load_config("development", tmp_path)
