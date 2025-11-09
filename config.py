"""
Configuration module for the TradingView Webhook Trade Recorder.
Loads environment variables and provides configuration settings.
"""

import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class Config:
    """Application configuration settings."""

    # Webhook Authentication
    WEBHOOK_API_KEY = os.getenv('WEBHOOK_API_KEY', '')

    # Timezone Configuration (PST/PDT)
    TIMEZONE = os.getenv('TIMEZONE', 'America/Los_Angeles')

    # Excel File Configuration
    EXCEL_FILE_PATH = os.getenv('EXCEL_FILE_PATH', 'trades_log.xlsx')

    # Sheet Names
    PRODUCTION_SHEET = 'Production Mode'
    TEST_SHEET = 'Test Mode'

    # Server Configuration
    PORT = int(os.getenv('PORT', 8000))
    HOST = os.getenv('HOST', '0.0.0.0')
    DEBUG = os.getenv('DEBUG', 'False').lower() == 'true'

    @classmethod
    def validate(cls):
        """Validate that required configuration is present."""
        errors: list[str] = []

        if not cls.WEBHOOK_API_KEY:
            errors.append("WEBHOOK_API_KEY is not set in environment variables")

        if len(cls.WEBHOOK_API_KEY) < 16:
            errors.append("WEBHOOK_API_KEY should be at least 16 characters for security")

        if errors:
            raise ValueError(f"Configuration errors:\n" + "\n".join(f"  - {e}" for e in errors))

        return True


# Validate configuration on import
try:
    Config.validate()
except ValueError as e:
    print(f"\n⚠️  WARNING: {e}")
    print("Please check your .env file and ensure WEBHOOK_API_KEY is set.\n")
