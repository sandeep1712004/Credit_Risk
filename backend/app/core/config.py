from pathlib import Path
from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    app_env: str = "development"
    secret_key: str = "development-only-change-me"
    database_url: str = "sqlite:///./crediscore.db"
    model_path: Path = Path("artifacts/credit_risk_pipeline.joblib")
    model_threshold: float = Field(default=0.5, ge=0, le=1)
    access_token_minutes: int = 30
    cors_origins: str = "http://127.0.0.1:5501"
    risk_low_max: float = Field(default=0.20, ge=0, le=1)
    risk_medium_max: float = Field(default=0.50, ge=0, le=1)
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @model_validator(mode='after')
    def validate_risk_bands(self):
        if self.risk_low_max >= self.risk_medium_max:
            raise ValueError('RISK_LOW_MAX must be less than RISK_MEDIUM_MAX')
        return self

settings = Settings()
