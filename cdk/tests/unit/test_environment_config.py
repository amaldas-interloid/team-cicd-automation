import json

import pytest

from config_loader import load_config


def create_config(tmp_path, environment, config):
    config_directory = tmp_path / environment
    config_directory.mkdir(parents=True)

    config_file = config_directory / "python.json"
    config_file.write_text(json.dumps(config))

    return tmp_path


def test_load_development_config():
    config = load_config("development")

    assert config["environment"] == "development"
    assert config["repository_name"] == "expense-tracker-dev"


def test_load_staging_config():
    config = load_config("staging")

    assert config["environment"] == "staging"
    assert config["repository_name"] == "expense-tracker-staging"


def test_load_production_config():
    config = load_config("production")

    assert config["environment"] == "production"
    assert config["repository_name"] == "expense-tracker-prod"


def test_invalid_environment():
    with pytest.raises(ValueError, match="Invalid environment"):
        load_config("testing")


def test_missing_configuration_file(tmp_path):
    with pytest.raises(ValueError, match="Configuration file not found"):
        load_config("development", tmp_path)


def test_invalid_json(tmp_path):
    config_directory = tmp_path / "development"
    config_directory.mkdir()

    config_file = config_directory / "python.json"
    config_file.write_text("{invalid json")

    with pytest.raises(ValueError, match="Invalid JSON configuration"):
        load_config("development", tmp_path)


def test_configuration_must_be_json_object(tmp_path):
    config_directory = tmp_path / "development"
    config_directory.mkdir()

    config_file = config_directory / "python.json"
    config_file.write_text(json.dumps(["development"]))

    with pytest.raises(ValueError, match="Configuration must be a JSON object"):
        load_config("development", tmp_path)


def test_missing_repository_name(tmp_path):
    config = {
        "environment": "development"
    }

    config_directory = create_config(
        tmp_path,
        "development",
        config,
    )

    with pytest.raises(ValueError, match="repository_name must be a non-empty string"):
        load_config("development", config_directory)


def test_empty_repository_name(tmp_path):
    config = {
        "environment": "development",
        "repository_name": "   ",
    }

    config_directory = create_config(
        tmp_path,
        "development",
        config,
    )

    with pytest.raises(ValueError, match="repository_name must be a non-empty string"):
        load_config("development", config_directory)


def test_environment_mismatch(tmp_path):
    config = {
        "environment": "staging",
        "repository_name": "expense-tracker-staging",
    }

    config_directory = create_config(
        tmp_path,
        "development",
        config,
    )

    with pytest.raises(ValueError, match="Environment mismatch"):
        load_config("development", config_directory)


