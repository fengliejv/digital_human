from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    HIFLY_API_KEY: str = ""
    HIFLY_BASE_URL: str = "https://hfw-api.hifly.cc"

    DASHSCOPE_API_KEY: str = ""
    DASHSCOPE_BASE_URL: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    DASHSCOPE_MODEL: str = "qwen3.6-plus"

    STORAGE_DIR: str = "storage"
    SQLITE_PATH: str = "storage/app.sqlite3"
    WHISPER_MODEL: str = "small"

    class Config:
        env_file = ".env"


settings = Settings()
