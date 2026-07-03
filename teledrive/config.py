import os

from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.environ.get("TELEDRIVE_BOT_TOKEN")
CHANNEL_ID = os.environ.get("TELEDRIVE_CHANNEL_ID")
BOT_API_BASE = os.environ.get("TELEDRIVE_BOT_API_BASE", "http://localhost:8081")
DB_PATH = os.environ.get("TELEDRIVE_DB_PATH", "files.db")

CHUNK_SIZE = 1_900_000_000  # stay under Telegram's 2GB local Bot API limit


def bot_api_url():
    if not BOT_TOKEN:
        raise RuntimeError("TELEDRIVE_BOT_TOKEN is not set")
    return f"{BOT_API_BASE}/bot{BOT_TOKEN}"


def channel_id():
    if not CHANNEL_ID:
        raise RuntimeError("TELEDRIVE_CHANNEL_ID is not set")
    return CHANNEL_ID
