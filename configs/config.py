import os

from dotenv import load_dotenv

load_dotenv()  # .env の読み込み


class Config:
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "default_key")
    SLACK_WEBHOOK_URL = os.getenv("SLACK_WEBHOOK_URL", "default_url")


WEAVIATE_URL = os.getenv("WEAVIATE_URL", "http://localhost:8080")

config = Config()
