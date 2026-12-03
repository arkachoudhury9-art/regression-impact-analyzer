import os

from langchain_openai import OpenAIEmbeddings

import config.settings  # noqa: F401


def get_embeddings() -> OpenAIEmbeddings:
    return OpenAIEmbeddings(
        model="openai/text-embedding-3-small",
        api_key=os.environ["API_KEY"],
        base_url=os.environ["BASE_URL"],
    )