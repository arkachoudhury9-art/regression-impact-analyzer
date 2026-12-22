from functools import lru_cache

from langfuse import Langfuse

from regression_agents.settings import env_optional


@lru_cache(maxsize=1)
def init_langfuse() -> Langfuse:
    """Create the process-wide Langfuse client from regression_agents/.env.

    The agents read .env with dotenv_values, so the LANGFUSE_* values never
    reach os.environ, where Langfuse looks for them. Building the client here
    registers it as the singleton that langfuse.openai uses. Tracing stays off
    when the keys are missing.
    """
    public_key = env_optional("LANGFUSE_PUBLIC_KEY")
    secret_key = env_optional("LANGFUSE_SECRET_KEY")
    return Langfuse(
        public_key=public_key,
        secret_key=secret_key,
        base_url=env_optional("LANGFUSE_BASE_URL"),
        environment=env_optional("LANGFUSE_TRACING_ENVIRONMENT"),
        tracing_enabled=bool(public_key and secret_key),
    )
