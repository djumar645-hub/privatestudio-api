from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    app_name: str = "PrivateStudio API"
    database_url: str = "sqlite:///./privatestudio.db"

settings = Settings()
