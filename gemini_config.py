from google.genai import types
import time 
from google.genai import errors 
MODEL = "gemini-3.5-flash"

def make_config(thinking_level: str ="low"):
    return types.GenerateContentConfig(
        thinking_config=types.ThinkingConfig(thinking_level=thinking_level),
    )

SUMMARIZER_CONFIG = make_config("low")
EXPLAINER_CONFIG = make_config("low")

# error 503
FALLBACKS = ["gemini-3.5-flash", "gemini-3.1-flash-lite"]

def generate(client, prompt, config, tries=3):
    last = None
    for model in [MODEL] + [m for m in FALLBACKS if m != MODEL]:
        for attempt in range(tries):
            try:
                return client.models.generate_content(model=model, contents=prompt, config=config)
            except errors.APIError as e:
                last = e
                if e.code not in (429, 500, 503, 504):
                    raise
                time.sleep(2 ** attempt)
    raise last