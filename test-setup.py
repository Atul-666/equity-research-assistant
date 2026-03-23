import os
from dotenv import load_dotenv
from google import genai
import time

load_dotenv()

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
time.sleep(5)

response = client.models.generate_content(
    model="gemini-2.0-flash-lite",
    contents="Say: setup successful!"
)

print(response.text)