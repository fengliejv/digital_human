from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    HIFLY_API_KEY: str = "2yCnoqU4W5W3PiD_YkJtf4WVb9cThbICz0fH55O8l88"
    HIFLY_BASE_URL: str = "https://hfw-api.hifly.cc"
    UPLOAD_DIR: str = "uploads"

    class Config:
        env_file = ".env"


settings = Settings()
