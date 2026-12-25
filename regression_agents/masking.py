"""Redact secrets from trace data before it is sent to Langfuse.

Only what Langfuse receives changes; the model still gets the original text.
This is pattern matching, so a secret in an unfamiliar shape can get through.
"""

import re

from langfuse.types import MaskOtelSpansParams, MaskOtelSpansResult, OtelSpanPatch

REDACTED = "[REDACTED]"

# Span attributes are often JSON text, where a line break is the two characters
# "\n" and a quote is \". The patterns allow for both.
_START = r"(?:(?<![A-Za-z0-9])|(?<=\\n)|(?<=\\t))"

# Values that are secrets wherever they appear.
_TOKENS = re.compile(
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?-----END [A-Z ]*PRIVATE KEY-----"
    rf"|{_START}(?:"
    r"(?:sk|pk)-[A-Za-z0-9_-]{16,}"  # OpenAI, OpenRouter, Langfuse
    r"|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}"
    r"|AKIA[0-9A-Z]{16}"  # AWS access key id
    r"|AIza[0-9A-Za-z_-]{35}"  # Google API key
    r"|xox[abprs]-[A-Za-z0-9-]{10,}"  # Slack
    r"|eyJ[A-Za-z0-9_-]{8,}\.eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}"  # JWT
    r")",
    re.DOTALL,
)

# Values that are secrets because of what surrounds them. Group 1 is kept.
_IN_CONTEXT = (
    # api_key = "literal", "password": "literal"
    re.compile(
        r"""((?:api[_-]?key|secret|passw(?:or)?d|token|encryption[_-]?key)\w*"""
        r"""\\*["']?\s*[:=]\s*\\*["'])[^"'\\\s]{8,}""",
        re.IGNORECASE,
    ),
    # .env style: SOME_API_KEY=value
    re.compile(
        r"""([A-Z0-9_]*(?:KEY|SECRET|TOKEN|PASSWORD)=)[^\s"'\\()\[\]{}]{8,}(?=$|[\s"'\\])"""
    ),
    # Authorization: Bearer value
    re.compile(r"""(Bearer\s+)[A-Za-z0-9._~+/-]{16,}=*"""),
    # postgres://user:password@host
    re.compile(r"""(://[^/\s:@"']+:)[^/\s@"']+(?=@)"""),
)


def redact(text: str) -> str:
    text = _TOKENS.sub(REDACTED, text)
    for pattern in _IN_CONTEXT:
        text = pattern.sub(rf"\g<1>{REDACTED}", text)
    return text


def mask_otel_spans(*, params: MaskOtelSpansParams) -> MaskOtelSpansResult | None:
    """Langfuse export hook: redact every text attribute of every span."""
    patches = {}
    for identifier, span in params.spans.items():
        changed = {
            key: masked
            for key, value in span.attributes.items()
            if isinstance(value, str) and (masked := redact(value)) != value
        }
        if changed:
            patches[identifier] = OtelSpanPatch(set_attributes=changed)
    return MaskOtelSpansResult(span_patches=patches) if patches else None
