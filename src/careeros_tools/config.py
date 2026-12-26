"""Shared Pydantic configuration for CareerOS email-scanning add-on tools."""
from __future__ import annotations

import json
import tomllib
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from .gmail_client import DEFAULT_QUERY

DEFAULT_CONFIG_DIR = Path.home() / ".config" / "careeros"
DEFAULT_CONFIG_FILE = DEFAULT_CONFIG_DIR / "config.toml"


class GmailSettings(BaseModel):
    """Shared Gmail OAuth settings used across all CareerOS email scanners."""

    credentials_path: Path = Field(default=DEFAULT_CONFIG_DIR / "credentials.json")
    token_path: Path = Field(default=DEFAULT_CONFIG_DIR / "token.json")

    @field_validator("credentials_path", "token_path", mode="before")
    @classmethod
    def _expand_path(cls, value: Path | str) -> Path:
        return Path(value).expanduser()


class JdScreenshotIntakeSettings(BaseModel):
    """Settings specific to the JD screenshot intake email scanner."""

    output_dir: Path = Field(default=Path.home() / "careeros-job-inbox")
    query: str = DEFAULT_QUERY
    language: str = "eng"

    @field_validator("output_dir", mode="before")
    @classmethod
    def _expand_output_dir(cls, value: Path | str) -> Path:
        return Path(value).expanduser()


class CareerOSSettings(BaseSettings):
    """Root configuration shared by CareerOS add-on tools."""

    model_config = SettingsConfigDict(
        env_prefix="CAREEROS_",
        env_nested_delimiter="__",
        env_file=".env",
        extra="ignore",
    )

    llm_wiki_dir: Path = Field(default=Path.home() / "llm-wiki")
    gmail: GmailSettings = Field(default_factory=GmailSettings)
    jd_intake: JdScreenshotIntakeSettings = Field(default_factory=JdScreenshotIntakeSettings)

    @field_validator("llm_wiki_dir", mode="before")
    @classmethod
    def _expand_wiki_dir(cls, value: Path | str) -> Path:
        return Path(value).expanduser()


def _read_config_file(config_path: Path) -> dict[str, Any]:
    if not config_path.exists():
        return {}
    if config_path.suffix.lower() == ".json":
        return json.loads(config_path.read_text(encoding="utf-8"))
    if config_path.suffix.lower() == ".toml":
        return tomllib.loads(config_path.read_text(encoding="utf-8"))
    raise ValueError(f"Unsupported config format: {config_path.suffix}")


def load_settings(config_path: Path | None = None) -> CareerOSSettings:
    """Load settings from an optional TOML/JSON file, .env, and CAREEROS_* env vars."""
    target = (config_path or DEFAULT_CONFIG_FILE).expanduser()
    file_data = _read_config_file(target)
    return CareerOSSettings(**file_data)
