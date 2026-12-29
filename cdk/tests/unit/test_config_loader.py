import json

import pytest

from config_loader import load_config, validate_bootstrap_qualifier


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
    ("environment", "repository_name", "bootstrap_qualifier"),
    [
        ("development", "expense-tracker-dev", "devh659fds"),
        ("staging", "expense-tracker-staging", "stgh659fds"),
        ("production", "expense-tracker-prod", "prdh659fds"),
    ],
)
def test_load_valid_config(
    tmp_path,
    environment,
    repository_name,
    bootstrap_qualifier,
):
    github_actions = {
        "role_name": "GitHubActionsECRPublisher",
        "cdk_deploy_role_name": f"GitHubActionsCDKDeployer-{environment}",
        "cdk_deploy_trust_mode": (
            "environment" if environment == "production" else "branch"
        ),
    }
    if environment == "production":
        github_actions["cdk_deploy_trusted_environment"] = "production"

    config = {
        "environment": environment,
        "bootstrap_qualifier": bootstrap_qualifier,
        "ecr": {
            "repository_name": repository_name,
            "image_scan_on_push": True,
            "image_tag_mutability": "IMMUTABLE",
            "max_image_count": 10,
        },
        "github_actions": github_actions,
    }

    create_config(tmp_path, environment, config)

    result = load_config(environment, tmp_path)

    assert result["environment"] == environment
    assert result["bootstrap_qualifier"] == bootstrap_qualifier
    assert result["ecr"]["repository_name"] == repository_name
    assert (
        result["github_actions"]["cdk_deploy_role_name"]
        == f"GitHubActionsCDKDeployer-{environment}"
    )
    assert (
        result["github_actions"]["cdk_deploy_trust_mode"]
        == github_actions["cdk_deploy_trust_mode"]
    )
    if environment == "production":
        assert (
            result["github_actions"]["cdk_deploy_trusted_environment"]
            == "production"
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
    ecr_config = {
        "repository_name": "expense-tracker-dev",
        "image_scan_on_push": True,
        "image_tag_mutability": "IMMUTABLE",
        "max_image_count": 10,
    }

    ecr_config[field] = value

    config = {
        "environment": "development",
        "bootstrap_qualifier": "devh659fds",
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
        ("cdk_deploy_trust_mode", None, "github_actions.cdk_deploy_trust_mode"),
        ("cdk_deploy_trust_mode", "", "github_actions.cdk_deploy_trust_mode"),
        (
            "cdk_deploy_trust_mode",
            "   ",
            "github_actions.cdk_deploy_trust_mode",
        ),
        (
            "cdk_deploy_trust_mode",
            " branch",
            "github_actions.cdk_deploy_trust_mode",
        ),
        (
            "cdk_deploy_trust_mode",
            "environment ",
            "github_actions.cdk_deploy_trust_mode",
        ),
        (
            "cdk_deploy_trust_mode",
            "tag",
            "github_actions.cdk_deploy_trust_mode",
        ),
        (
            "cdk_deploy_trust_mode",
            "BRANCH",
            "github_actions.cdk_deploy_trust_mode",
        ),
        (
            "cdk_deploy_trust_mode",
            "Environment",
            "github_actions.cdk_deploy_trust_mode",
        ),
        ("cdk_deploy_trust_mode", 123, "github_actions.cdk_deploy_trust_mode"),
        ("cdk_deploy_trust_mode", True, "github_actions.cdk_deploy_trust_mode"),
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
        "cdk_deploy_trust_mode": "branch",
    }
    if value is None:
        github_actions_config.pop(field)
    else:
        github_actions_config[field] = value

    config = {
        "environment": "development",
        "bootstrap_qualifier": "devh659fds",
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


@pytest.mark.parametrize(
    ("trusted_environment", "error_message"),
    [
        (None, "non-empty string"),
        ("", "non-empty string"),
        ("   ", "non-empty string"),
        (123, "non-empty string"),
        (True, "non-empty string"),
        ([], "non-empty string"),
        (" production", "leading or trailing whitespace"),
        ("production ", "leading or trailing whitespace"),
        ("*", "wildcard"),
        ("prod*", "wildcard"),
        ("prod?", "wildcard"),
        ("production*", "wildcard"),
    ],
)
def test_environment_trust_mode_requires_valid_trusted_environment(
    tmp_path,
    trusted_environment,
    error_message,
):
    github_actions_config = {
        "role_name": "GitHubActionsECRPublisher-production",
        "cdk_deploy_role_name": "GitHubActionsCDKDeployer-production",
        "cdk_deploy_trust_mode": "environment",
    }
    if trusted_environment is not None:
        github_actions_config["cdk_deploy_trusted_environment"] = (
            trusted_environment
        )

    config = {
        "environment": "production",
        "bootstrap_qualifier": "prdh659fds",
        "ecr": {
            "repository_name": "expense-tracker-prod",
            "image_scan_on_push": True,
            "image_tag_mutability": "IMMUTABLE",
            "max_image_count": 10,
        },
        "github_actions": github_actions_config,
    }

    create_config(tmp_path, "production", config)

    with pytest.raises(
        ValueError,
        match=f"github_actions\\.cdk_deploy_trusted_environment.*{error_message}",
    ):
        load_config("production", tmp_path)


def test_environment_trust_mode_rejects_explicit_null_trusted_environment(
    tmp_path,
):
    config = {
        "environment": "production",
        "bootstrap_qualifier": "prdh659fds",
        "ecr": {
            "repository_name": "expense-tracker-prod",
            "image_scan_on_push": True,
            "image_tag_mutability": "IMMUTABLE",
            "max_image_count": 10,
        },
        "github_actions": {
            "role_name": "GitHubActionsECRPublisher-production",
            "cdk_deploy_role_name": "GitHubActionsCDKDeployer-production",
            "cdk_deploy_trust_mode": "environment",
            "cdk_deploy_trusted_environment": None,
        },
    }

    create_config(tmp_path, "production", config)

    with pytest.raises(
        ValueError,
        match="github_actions.cdk_deploy_trusted_environment must be a non-empty string",
    ):
        load_config("production", tmp_path)


@pytest.mark.parametrize(
    "conflicting_environment",
    ["production", "", "   ", 123, True, [], None],
)
def test_branch_trust_mode_rejects_trusted_environment(
    tmp_path,
    conflicting_environment,
):
    config = {
        "environment": "development",
        "bootstrap_qualifier": "devh659fds",
        "ecr": {
            "repository_name": "expense-tracker-dev",
            "image_scan_on_push": True,
            "image_tag_mutability": "IMMUTABLE",
            "max_image_count": 10,
        },
        "github_actions": {
            "role_name": "GitHubActionsECRPublisher",
            "cdk_deploy_role_name": "GitHubActionsCDKDeployer-development",
            "cdk_deploy_trust_mode": "branch",
            "cdk_deploy_trusted_environment": conflicting_environment,
        },
    }

    create_config(tmp_path, "development", config)

    with pytest.raises(
        ValueError,
        match=(
            "github_actions.cdk_deploy_trusted_environment must not be "
            "provided when cdk_deploy_trust_mode is 'branch'"
        ),
    ):
        load_config("development", tmp_path)


def test_production_rejects_branch_trust_mode(tmp_path):
    config = {
        "environment": "production",
        "bootstrap_qualifier": "prdh659fds",
        "ecr": {
            "repository_name": "expense-tracker-prod",
            "image_scan_on_push": True,
            "image_tag_mutability": "IMMUTABLE",
            "max_image_count": 10,
        },
        "github_actions": {
            "role_name": "GitHubActionsECRPublisher-production",
            "cdk_deploy_role_name": "GitHubActionsCDKDeployer-production",
            "cdk_deploy_trust_mode": "branch",
        },
    }

    create_config(tmp_path, "production", config)

    with pytest.raises(
        ValueError,
        match=(
            "github_actions.cdk_deploy_trust_mode must be 'environment' "
            "for production"
        ),
    ):
        load_config("production", tmp_path)


@pytest.mark.parametrize("environment", ["development", "staging"])
def test_non_production_rejects_environment_trust_mode(tmp_path, environment):
    config = {
        "environment": environment,
        "bootstrap_qualifier": "devh659fds",
        "ecr": {
            "repository_name": f"expense-tracker-{environment}",
            "image_scan_on_push": True,
            "image_tag_mutability": "IMMUTABLE",
            "max_image_count": 10,
        },
        "github_actions": {
            "role_name": f"GitHubActionsECRPublisher-{environment}",
            "cdk_deploy_role_name": f"GitHubActionsCDKDeployer-{environment}",
            "cdk_deploy_trust_mode": "environment",
            "cdk_deploy_trusted_environment": environment,
        },
    }

    create_config(tmp_path, environment, config)

    with pytest.raises(
        ValueError,
        match=(
            "github_actions.cdk_deploy_trust_mode must be 'branch' "
            f"for {environment}"
        ),
    ):
        load_config(environment, tmp_path)


@pytest.mark.parametrize(
    "qualifier",
    [
        "a",
        "0",
        "hnb659fds",
        "devh659fds",
        "stgh659fds",
        "prdh659fds",
        "0123456789",
        "custom01",
    ],
)
def test_validate_bootstrap_qualifier_accepts_valid_values(qualifier):
    assert validate_bootstrap_qualifier(qualifier) == qualifier


@pytest.mark.parametrize(
    ("qualifier", "error_message"),
    [
        (None, "non-empty string"),
        ("", "non-empty string"),
        ("   ", "non-empty string"),
        ("\t", "non-empty string"),
        ("\n", "non-empty string"),
        (123, "non-empty string"),
        (True, "non-empty string"),
        ([], "non-empty string"),
        (" devh659fds", "leading or trailing whitespace"),
        ("devh659fds ", "leading or trailing whitespace"),
        ("devh659fds\n", "leading or trailing whitespace"),
        ("dev h659", "whitespace"),
        ("dev\th659", "whitespace"),
        ("dev\nh659", "whitespace"),
        ("*", "wildcard"),
        ("?", "wildcard"),
        ("dev*", "wildcard"),
        ("dev?", "wildcard"),
        ("dev*h659", "wildcard"),
        ("devh659fds1", "at most 10 characters"),
        ("abcdefghijk", "at most 10 characters"),
        ("DEVH659FDS", "lowercase alphanumeric"),
        ("Dev123", "lowercase alphanumeric"),
        ("dev-123", "lowercase alphanumeric"),
        ("dev_123", "lowercase alphanumeric"),
        ("dev.123", "lowercase alphanumeric"),
        ("dev/123", "lowercase alphanumeric"),
        ("dév123", "lowercase alphanumeric"),
    ],
)
def test_validate_bootstrap_qualifier_rejects_invalid_values(
    qualifier,
    error_message,
):
    with pytest.raises(
        ValueError,
        match=f"bootstrap_qualifier.*{error_message}",
    ):
        validate_bootstrap_qualifier(qualifier)


def test_missing_bootstrap_qualifier_in_config_raises(tmp_path):
    config = {
        "environment": "development",
        "ecr": {
            "repository_name": "expense-tracker-dev",
            "image_scan_on_push": True,
            "image_tag_mutability": "IMMUTABLE",
            "max_image_count": 10,
        },
        "github_actions": {
            "role_name": "GitHubActionsECRPublisher",
            "cdk_deploy_role_name": "GitHubActionsCDKDeployer-development",
            "cdk_deploy_trust_mode": "branch",
        },
    }

    create_config(tmp_path, "development", config)

    with pytest.raises(ValueError, match="bootstrap_qualifier"):
        load_config("development", tmp_path)


@pytest.mark.parametrize(
    ("qualifier", "error_message"),
    [
        (None, "non-empty string"),
        ("", "non-empty string"),
        ("DEV123", "lowercase alphanumeric"),
        ("dev-123", "lowercase alphanumeric"),
        ("dev*", "wildcard"),
        ("devh659fds1", "at most 10 characters"),
    ],
)
def test_invalid_bootstrap_qualifier_in_config_raises(
    tmp_path,
    qualifier,
    error_message,
):
    config = {
        "environment": "development",
        "bootstrap_qualifier": qualifier,
        "ecr": {
            "repository_name": "expense-tracker-dev",
            "image_scan_on_push": True,
            "image_tag_mutability": "IMMUTABLE",
            "max_image_count": 10,
        },
        "github_actions": {
            "role_name": "GitHubActionsECRPublisher",
            "cdk_deploy_role_name": "GitHubActionsCDKDeployer-development",
            "cdk_deploy_trust_mode": "branch",
        },
    }

    create_config(tmp_path, "development", config)

    with pytest.raises(
        ValueError,
        match=f"bootstrap_qualifier.*{error_message}",
    ):
        load_config("development", tmp_path)
