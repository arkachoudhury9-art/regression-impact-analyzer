
import os

from anthropic import AsyncAnthropic
from config.settings import BACKEND_ENV_PATH
from dotenv import load_dotenv
from langchain_anthropic import ChatAnthropic
from openai import AsyncOpenAI

load_dotenv(BACKEND_ENV_PATH)

openrouter_client = AsyncOpenAI(
    api_key=os.environ["OPENROUTER_API_KEY"],
    base_url="https://openrouter.ai/api/v1",
)

LOW_MEDIUM_MODEL = "openai/gpt-6-luna"

ANTHROPIC_MODEL = "claude-sonnet-5-5"
ANTHROPIC_LOW_MODEL = "claude-haiku-5-5"

anthropic_client = AsyncAnthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

anthropic_chat_model = ChatAnthropic(
    model=ANTHROPIC_MODEL,
    async_client=anthropic_client,
    streaming=True,
)
