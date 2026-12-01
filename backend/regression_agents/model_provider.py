
import os

from config.settings import BACKEND_ENV_PATH
from dotenv import load_dotenv
from openai import AsyncOpenAI

load_dotenv(BACKEND_ENV_PATH)

openrouter_client = AsyncOpenAI(
    api_key=os.environ["OPENROUTER_API_KEY"],
    base_url="https://openrouter.ai/api/v1",
)

LOW_MEDIUM_MODEL = "openai/gpt-6-luna"
