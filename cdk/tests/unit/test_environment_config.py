import json

import pytest

from config_loader import load_config


def create_config(tmp_path, environment, config):
    config_directory = tmp_path / environment
    config_directory.mkdir(parents=True)

    config_file = config_directory / "python.json"

    if isinstance(config, str):
        config_file.write_text(config, encoding="utf-8")
    else:
        config_file.write_text(
            json.dumps(config),
            encoding="utf-8",
        )

    return tmp_path


def valid_config(environment="development"):
    github_actions = {
        "role_name": "GitHubActionsECRPublisher",
        "cdk_deploy_role_name": f"GitHubActionsCDKDeployer-{environment}",
        "cdk_deploy_trust_mode": (
            "environment" if environment == "production" else "branch"
        ),
    }
    if environment == "production":
        github_actions["cdk_deploy_trusted_environment"] = "production"

    return {
        "environment": environment,
        "bootstrap_qualifier": "devh659fds",
        "ecr": {
            "repository_name": "expense-tracker-dev",
            "image_scan_on_push": True,
            "image_tag_mutability": "IMMUTABLE",
            "max_image_count": 10,
        },
        "github_actions": github_actions,
    }


def test_load_development_config():
    config = load_config("development")

    assert config["environment"] == "development"
    assert config["bootstrap_qualifier"] == "devh659fds"
    assert config["ecr"]["repository_name"] == "expense-tracker-dev"
    assert (
        config["github_actions"]["cdk_deploy_role_name"]
        == "GitHubActionsCDKDeployer-development"
    )
    assert config["github_actions"]["cdk_deploy_trust_mode"] == "branch"
    assert "cdk_deploy_trusted_environment" not in config["github_actions"]


def test_load_staging_config():
    config = load_config("staging")

    assert config["environment"] == "staging"
    assert config["bootstrap_qualifier"] == "stgh659fds"
    assert config["ecr"]["repository_name"] == "expense-tracker-staging"
    assert (
        config["github_actions"]["cdk_deploy_role_name"]
        == "GitHubActionsCDKDeployer-staging"
    )
    assert config["github_actions"]["cdk_deploy_trust_mode"] == "branch"
    assert "cdk_deploy_trusted_environment" not in config["github_actions"]


def test_load_production_config():
    config = load_config("production")

    assert config["environment"] == "production"
    assert config["bootstrap_qualifier"] == "prdh659fds"
    assert config["ecr"]["repository_name"] == "expense-tracker-prod"
    assert (
        config["github_actions"]["cdk_deploy_role_name"]
        == "GitHubActionsCDKDeployer-production"
    )
    assert config["github_actions"]["cdk_deploy_trust_mode"] == "environment"
    assert (
        config["github_actions"]["cdk_deploy_trusted_environment"]
        == "production"
    )


def test_environment_bootstrap_qualifiers_are_distinct():
    qualifiers = [
        load_config(environment)["bootstrap_qualifier"]
        for environment in ("development", "staging", "production")
    ]
    assert len(set(qualifiers)) == 3


def test_invalid_environment():
    with pytest.raises(ValueError, match="Invalid environment"):
        load_config("testing")


def test_missing_configuration_file(tmp_path):
    with pytest.raises(ValueError, match="Configuration file not found"):
        load_config("development", tmp_path)


def test_invalid_json(tmp_path):
    create_config(tmp_path, "development", "{invalid json")

    with pytest.raises(ValueError, match="Invalid JSON configuration"):
        load_config("development", tmp_path)


def test_configuration_must_be_json_object(tmp_path):
    create_config(
        tmp_path,
        "development",
        ["development"],
    )

    with pytest.raises(ValueError, match="Configuration must be a JSON object"):
        load_config("development", tmp_path)


def test_environment_mismatch(tmp_path):
    config = valid_config("staging")

    create_config(tmp_path, "development", config)

    with pytest.raises(ValueError, match="Environment mismatch"):
        load_config("development", tmp_path)


def test_missing_ecr_configuration(tmp_path):
    config = {
        "environment": "development",
        "bootstrap_qualifier": "devh659fds",
    }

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
    config = valid_config()
    config["ecr"][field] = value

    create_config(tmp_path, "development", config)

    with pytest.raises(ValueError, match=error_message):
        load_config("development", tmp_path)


def test_load_infrastructure_config_includes_cdk_deploy_role_name():
    from aws_cdk import App
    from infrastructure_config import load_infrastructure_config

    app = App(
        context={
            "environment": "staging",
            "github-owner": "test-owner",
            "github-repository": "test-repository",
            "trusted-branch": "main",
        }
    )

    infra_config = load_infrastructure_config(app)

    assert infra_config.environment == "staging"
    assert (
        infra_config.stack_properties["role_name"]
        == "GitHubActionsECRPublisher-staging"
    )
    assert (
        infra_config.stack_properties["cdk_deploy_role_name"]
        == "GitHubActionsCDKDeployer-staging"
    )
    assert (
        infra_config.stack_properties["bootstrap_qualifier"] == "stgh659fds"
    )
    assert infra_config.stack_properties["cdk_deploy_trust_mode"] == "branch"
    assert (
        infra_config.stack_properties["cdk_deploy_trusted_environment"] is None
    )


@pytest.mark.parametrize(
    (
        "environment",
        "expected_qualifier",
        "expected_mode",
        "expected_trusted_env",
    ),
    [
        ("development", "devh659fds", "branch", None),
        ("staging", "stgh659fds", "branch", None),
        ("production", "prdh659fds", "environment", "production"),
    ],
)
def test_load_infrastructure_config_maps_deploy_trust_settings(
    environment,
    expected_qualifier,
    expected_mode,
    expected_trusted_env,
):
    from aws_cdk import App
    from infrastructure_config import load_infrastructure_config

    app = App(
        context={
            "environment": environment,
            "github-owner": "test-owner",
            "github-repository": "test-repository",
            "trusted-branch": "main",
        }
    )

    infra_config = load_infrastructure_config(app)

    assert infra_config.stack_properties["trusted_branch"] == "main"
    assert (
        infra_config.stack_properties["bootstrap_qualifier"]
        == expected_qualifier
    )
    assert (
        infra_config.stack_properties["cdk_deploy_trust_mode"]
        == expected_mode
    )
    assert (
        infra_config.stack_properties["cdk_deploy_trusted_environment"]
        == expected_trusted_env
    )


def test_load_infrastructure_config_requires_trusted_branch_for_production():
    from aws_cdk import App
    from infrastructure_config import load_infrastructure_config

    app = App(
        context={
            "environment": "production",
            "github-owner": "test-owner",
            "github-repository": "test-repository",
        }
    )

    with pytest.raises(ValueError, match="trusted-branch"):
        load_infrastructure_config(app)



