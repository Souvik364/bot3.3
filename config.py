import os
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

load_dotenv()

class Settings(BaseSettings):
    BOT_TOKEN: str
    ADMIN_IDS: list[int]
    GOOGLE_SHEETS_CREDENTIALS_FILE: str = "google_sheets.json" # Path to secret file
    PAYMENT_UPI_ID: str | None = None
    PORT: int = 8000
    ENV: str = "dev" # dev or prod

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

try:
    config = Settings()
    # Basic validation hack if pydantic doesn't catch list parsing from env string
    if isinstance(config.ADMIN_IDS, str):
        # Allow comma separated string in .env
        config.ADMIN_IDS = [int(x.strip()) for x in config.ADMIN_IDS.split(',') if x.strip()]
except Exception as e:
    print(f"Error loading config: {e}")
    # Fallback or exit? For now, re-raise to fail fast
    raise e
