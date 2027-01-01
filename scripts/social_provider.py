"""Select a paid model gateway explicitly from dedicated deployment credentials.

OpenRouter is selected only when its own key has been configured. A failing
OpenRouter request is never retried against Groq or a different account. The
existing Groq configuration remains usable until the operator installs a key.
"""
import os
from urllib.parse import urlparse

OPENROUTER = "https://openrouter.ai/api/v1/chat/completions"
GROQ = "https://api.groq.com/openai/v1/chat/completions"
GENERATOR_MODEL = "openai/gpt-oss-20b"
REVIEW_MODEL = "openai/gpt-oss-120b"


def gateway(endpoint):
    host = urlparse(endpoint).hostname
    return {"openrouter.ai": "openrouter", "api.groq.com": "groq"}.get(host, "custom")


def publisher_backend(backend_class):
    key = os.getenv("OPENROUTER_API_KEY", "").strip()
    if key:
        return backend_class(OPENROUTER, GENERATOR_MODEL, key)
    return backend_class.from_env()


def reply_configuration():
    key = os.getenv("MIMBO_REPLY_OPENROUTER_KEY", "").strip()
    if key:
        return OPENROUTER, key
    return GROQ, os.getenv("MIMBO_REPLY_MODEL_KEY", "")
