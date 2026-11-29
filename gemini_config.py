from google.genai import types
MODEL = "gemini-3.6-flash"

def make_config(thinking_level: str ="low"):
    return types.GenerateContentConfig(
        thinking_config=types.ThinkingConfig(thinking_level=thinking_level),
    )

SUMMARIZER_CONFIG = make_config("low")
EXPLAINER_CONFIG = make_config("low")
