import json
from pathlib import Path


ALLOWED_ENVIRONMENTS = {
    "development",
    "staging",
    "production",
}


def load_config(
    environment: str,
    config_directory: Path | None = None,
) -> dict:
    """Load and validate Python infrastructure configuration."""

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

    if not config_path.exists():
        raise ValueError(f"Configuration file not found: {config_path}")

    try:
        with config_path.open() as config_file:
            config = json.load(config_file)
    except json.JSONDecodeError as error:
        raise ValueError(
            f"Invalid JSON configuration: {config_path}"
        ) from error

    if not isinstance(config, dict):
        raise ValueError("Configuration must be a JSON object")

    if config.get("environment") != environment:
        raise ValueError(
            f"Environment mismatch in configuration: expected {environment}"
        )

    repository_name = config.get("repository_name")

    if not isinstance(repository_name, str) or not repository_name.strip():
        raise ValueError("repository_name must be a non-empty string")

    return config
