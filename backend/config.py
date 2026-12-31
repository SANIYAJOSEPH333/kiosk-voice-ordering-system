import os
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    PROJECT_NAME: str = "Voice Restaurant Self-Ordering Kiosk"
    API_V1_STR: str = "/api"
    # Support PostgreSQL with fallback to SQLite for immediate local execution
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./kiosk.db")
    TAX_RATE: float = 0.05  # 5% GST
    RESTAURANT_NAME: str = "വൈന്നേരം"
    RESTAURANT_TAGLINE: str = "Traditional Kerala Delicacies & Tea Stall"
    UPI_VPA: str = "vainneram@upi"
    
    # Deepgram STT Configuration (Primary Cloud STT)
    DEEPGRAM_API_KEY: str = os.getenv("DEEPGRAM_API_KEY", "")
    DEEPGRAM_MODEL: str = os.getenv("DEEPGRAM_MODEL", "nova-2")
    DEEPGRAM_API_URL: str = os.getenv("DEEPGRAM_API_URL", "https://api.deepgram.com/v1/listen")
    
    # Sarvam Saaras v4 STT Configuration (Primary Malayalam STT)
    SARVAM_API_KEY: str = os.getenv("SARVAM_API_KEY", "")
    SARVAM_MODEL: str = os.getenv("SARVAM_MODEL", "saaras:v4")
    SARVAM_API_URL: str = os.getenv("SARVAM_API_URL", "https://api.sarvam.ai/speech-to-text")

    # Gemini NLU Configuration (Primary Malayalam Natural Language Understanding)
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
    DEFAULT_LANGUAGE_CODE: str = "ml-IN"
    
    # TTS Configuration (Primary Malayalam Speech Synthesis)
    TTS_LANGUAGE: str = os.getenv("TTS_LANGUAGE", "ml-IN")
    TTS_VOICE: str = os.getenv("TTS_VOICE", "ml-IN-Standard-A")
    TTS_TLD: str = os.getenv("TTS_TLD", "com")
    
    # Confidence Thresholds
    CONFIDENCE_THRESHOLD_HIGH: float = 0.85
    CONFIDENCE_THRESHOLD_MEDIUM: float = 0.65
    DEBUG_VOICE_PIPELINE: bool = True

    # CORS
    BACKEND_CORS_ORIGINS: list[str] = ["*"]

    model_config = SettingsConfigDict(case_sensitive=True, env_file=".env", extra="ignore")

settings = Settings()

