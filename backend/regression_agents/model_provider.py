import os

import config.settings  # noqa: F401
from langchain_openai import ChatOpenAI
from openai import AsyncOpenAI

openrouter_client = AsyncOpenAI(
    api_key=os.environ["API_KEY"],
    base_url=os.environ["BASE_URL"],
)

LOW_MEDIUM_MODEL = "openai/gpt-6-luna"

openrouter_chat_model = ChatOpenAI(
    model=LOW_MEDIUM_MODEL,
    api_key=os.environ["API_KEY"],
    base_url=os.environ["BASE_URL"],
    async_client=openrouter_client.chat.completions,
)
