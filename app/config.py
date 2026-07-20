from pydantic_settings import BaseSettings

#Initial settings for DB connections & Pagination - set via environment file. I've included an example env file for this that should be renamed - ordinarily, env files shouldn't be uploaded to git.
class Settings(BaseSettings):
    database_url: str
    test_database_url: str
    secret_key: str
    access_token_expiring_minutes: int = 60
    default_page_size: int = 100
    max_page_size: int = 500

    class Config:
        env_file = "zeroDeposit.env"

settings = Settings()