from google import genai
from google.genai import types
from app.config import get_settings

settings = get_settings()

def get_search_tool():
    """
    Returns the Google Search Retrieval tool configuration for Gemini.
    """
    return types.Tool(
        google_search=types.GoogleSearch()
    )

def get_gemini_client(api_key: str = None):
    """
    Get configured Gemini Client.
    """
    key = api_key or settings.gemini_api_key
    return genai.Client(api_key=key)

