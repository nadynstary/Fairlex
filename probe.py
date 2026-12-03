import os
from dotenv import load_dotenv
from google import genai

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

for m in ["gemini-3.5-flash", "gemini-3.6-flash", "gemini-3.7-flash",
          "gemini-3.8-flash", "gemini-3.1-flash-lite", "gemini-flash-latest"]:
    try:
        r = client.models.generate_content(model=m, contents="Say OK")
        print("WORKS  ", m, "->", r.text.strip()[:20])
    except Exception as e:
        print("FAILS  ", m, "->", str(e)[:70])