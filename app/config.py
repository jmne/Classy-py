from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql+asyncpg://postgres:password@localhost:5432/classy_db"
    # Path to the firebase credentials JSON file
    FIREBASE_CREDENTIALS_PATH: str = "firebase-credentials.json"
    
    OPENCAGE_API_KEY: str = ""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()
