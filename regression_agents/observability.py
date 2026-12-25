from functools import lru_cache

from langfuse import Langfuse
from langfuse.span_filter import is_default_export_span

from regression_agents.masking import mask_otel_spans
from regression_agents.settings import env_optional


@lru_cache(maxsize=1)
def init_langfuse() -> Langfuse:
    """Create the process-wide Langfuse client from regression_agents/.env.

    The agents read .env with dotenv_values, so the LANGFUSE_* values never
    reach os.environ, where Langfuse looks for them. Building the client here
    registers it as the singleton that langfuse.openai uses. Tracing stays off
    when the keys are missing or LANGFUSE_TRACING_ENABLED is false.
    """
    public_key = env_optional("LANGFUSE_PUBLIC_KEY")
    secret_key = env_optional("LANGFUSE_SECRET_KEY")
    enabled = (env_optional("LANGFUSE_TRACING_ENABLED") or "true").lower() != "false"
    return Langfuse(
        public_key=public_key,
        secret_key=secret_key,
        base_url=env_optional("LANGFUSE_BASE_URL"),
        environment=env_optional("LANGFUSE_TRACING_ENVIRONMENT"),
        tracing_enabled=bool(enabled and public_key and secret_key),
        # Redacts secrets from every span just before it is exported.
        mask_otel_spans=mask_otel_spans,
        # LangChain model calls are seen twice: by the CallbackHandler and by the
        # langfuse.openai patch. Drop the patch's copy, which has the default name.
        # So every direct OpenAI call needs a name=, or it is not exported.
        should_export_span=lambda span: (
            is_default_export_span(span) and span.name != "OpenAI-generation"
        ),
    )
