import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[2] / ".env")


def groq_api_key() -> str:
    key = os.getenv("GROQ_API_KEY")
    if not key or key.startswith("replace-with-"):
        raise RuntimeError("GROQ_API_KEY is missing; set it in the repository .env file.")
    return key
