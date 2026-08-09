"""Configuration loaded from env (or .env file)."""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    cors_origins: str = "*"

    # Bangumi (self-hosted bangumi/server Docker image or bgm.tv)
    bangumi_url: str = "https://api.bgm.tv"
    bangumi_token: str = ""

    # AniList GraphQL
    anilist_url: str = "https://graphql.anilist.co"

    # Fuzzy match floor (used by future filters; rank is unaffected)
    fuzz_threshold: int = 80

    # 啟用的來源（逗號分隔）；停用的來源不參與搜尋
    enabled_sources: str = "bangumi,anilist"


settings = Settings()
