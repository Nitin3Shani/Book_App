from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.orm import DeclarativeBase

class Base(DeclarativeBase):
    pass

class Settings(BaseSettings):
    DATABASE_URL: str
    JWT_SECRET: str
    JWT_ALGORITHM: str

    model_config = SettingsConfigDict(
        env_file= '.env',
        env_file_encoding= 'utf-8',
        extra= 'ignore'
    )

settings = Settings()
