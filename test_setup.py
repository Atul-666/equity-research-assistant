"""Quick check that the Gemini key works. Run: python test_setup.py"""
import os

from dotenv import load_dotenv
from google import genai

from config import CHAT_MODEL

load_dotenv()
key = os.getenv("GEMINI_API_KEY")
if not key:
    raise SystemExit("GEMINI_API_KEY is missing. Copy .env.example to .env and add your key.")

client = genai.Client(api_key=key)
reply = client.models.generate_content(model=CHAT_MODEL, contents="Reply with exactly: setup successful")
print(reply.text.strip())
