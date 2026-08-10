import os
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

class Settings(BaseSettings):
    """
    Application configuration for DataSheriff loaded from environment variables.
    """
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    # LLM Configuration — Google Gemini (free tier available)
    # Get your free key at https://aistudio.google.com/app/apikey
    google_api_key: Optional[str] = Field(None, description="Google Gemini API Key")
    llm_model: str = Field("gemini-1.5-flash", description="Gemini model to use (free: gemini-1.5-flash)")

    # DataHub Configuration
    datahub_gms_url: str = Field("http://localhost:8080", description="DataHub GMS URL")
    datahub_token: Optional[str] = Field(None, description="DataHub Auth Token")

    # GitHub Configuration
    github_token: Optional[str] = Field(None, description="GitHub Token")
    github_repo: Optional[str] = Field(None, description="GitHub Repo for PRs")

    # Slack Configuration
    slack_bot_token: Optional[str] = Field(None, description="Slack Bot Token")
    slack_channel: Optional[str] = Field(None, description="Slack Channel for incidents")

    # DataSheriff Configuration
    watchdog_poll_interval_seconds: int = Field(30, description="Polling interval in seconds")
    incident_severity_threshold: str = Field("medium", description="Threshold to act on")
    auto_create_pr: bool = Field(True, description="Whether to auto-create PRs")
    auto_write_back_to_datahub: bool = Field(True, description="Write metadata back to DataHub")

    # Database
    database_url: str = Field("sqlite+aiosqlite:///./datasheriff.db", description="DB URL")

    # API Server
    api_host: str = Field("0.0.0.0", description="API Host")
    api_port: int = Field(8000, description="API Port")


# Create a global instance
settings = Settings()
