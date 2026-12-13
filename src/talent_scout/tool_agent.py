
import os

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

from src.talent_scout.jobs_api import search_jobs

load_dotenv(override=True)


def create_search_model():
    """Create Gemini with the Adzuna search tool bound to it."""

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise RuntimeError(
            "GEMINI_API_KEY is missing. Check your local .env file."
        )

    model = ChatGoogleGenerativeAI(
        model="gemini-3.5-flash-lite",
        api_key=api_key,
        max_retries=3,
        timeout=60,
    )

    return model.bind_tools([search_jobs])


search_model = create_search_model()
