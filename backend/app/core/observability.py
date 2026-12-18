import logging
from contextlib import contextmanager
from typing import Any

from app.core.config import settings

logger = logging.getLogger(__name__)


def _create_client():
    """Initialize Langfuse only when all required credentials are configured."""
    if not all(
        (
            settings.langfuse_public_key,
            settings.langfuse_secret_key,
            settings.langfuse_host,
        )
    ):
        logger.info(
            "Langfuse tracing is disabled: credentials are not configured."
        )
        return None

    try:
        from langfuse import Langfuse

        client = Langfuse(
            public_key=settings.langfuse_public_key,
            secret_key=settings.langfuse_secret_key,
            host=settings.langfuse_host,
        )
        logger.info("Langfuse tracing initialized.")
        return client
    except Exception:
        logger.exception(
            "Langfuse initialization failed. Tracing is disabled."
        )
        return None


langfuse_client = _create_client()


@contextmanager
def observe(
    *,
    name: str,
    as_type: str,
    model: str,
    metadata: dict[str, Any] | None = None,
):
    """Create a Langfuse observation without making it a runtime dependency."""
    if langfuse_client is None:
        yield None
        return

    try:
        observation_context = langfuse_client.start_as_current_observation(
            name=name,
            as_type=as_type,
            model=model,
            metadata=metadata or {},
        )
        observation = observation_context.__enter__()
    except Exception:
        logger.exception("Could not start Langfuse observation: %s", name)
        yield None
        return

    try:
        yield observation
    except BaseException as operation_error:
        try:
            observation_context.__exit__(
                type(operation_error),
                operation_error,
                operation_error.__traceback__,
            )
        except Exception:
            logger.exception(
                "Langfuse failed while closing observation: %s", name
            )
        raise
    else:
        try:
            observation_context.__exit__(None, None, None)
        except Exception:
            logger.exception(
                "Langfuse failed while closing observation: %s", name
            )


def flush_langfuse() -> None:
    """Flush pending traces without affecting application shutdown."""
    if langfuse_client is None:
        return

    try:
        langfuse_client.flush()
    except Exception:
        logger.exception("Could not flush Langfuse observations.")


def update_observation(observation, **kwargs) -> None:
    """Update an observation without affecting the application operation."""
    if observation is None:
        return

    try:
        observation.update(**kwargs)
    except Exception:
        logger.exception("Could not update Langfuse observation.")


def extract_gemini_usage(usage_metadata) -> dict[str, int]:
    """Extract provider-reported token usage in Langfuse format."""
    if usage_metadata is None:
        return {}

    field_mapping = {
        "prompt_token_count": "input",
        "response_token_count": "output",
        "total_token_count": "total",
    }

    usage = {}

    for gemini_field, langfuse_field in field_mapping.items():
        value = getattr(usage_metadata, gemini_field, None)

        if isinstance(value, int) and value >= 0:
            usage[langfuse_field] = value

    return usage