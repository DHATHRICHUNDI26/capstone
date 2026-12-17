import logging
from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID
from app.core.database import SessionLocal
from app.models.ai_usage_log import AIUsageLog
logger = logging.getLogger(__name__)
def record_ai_usage(
    *,
    user_id: UUID | None,
    model_name: str,
    operation: str,
    input_tokens: int = 0,
    output_tokens: int = 0,
    latency_ms: int = 0,
    status: str = "success",
) -> None:
    """Persist AI usage without disrupting the main AI operation."""
    db = None
    try:
        db = SessionLocal()
        usage_log = AIUsageLog(
            user_id=user_id,
            model_name=model_name,
            operation=operation,
            input_tokens=max(0, int(input_tokens)),
            output_tokens=max(0, int(output_tokens)),
            latency_ms=max(0, int(latency_ms)),
            estimated_cost=Decimal("0"),
            status=status,
            created_at=datetime.now(timezone.utc),
        )
        db.add(usage_log)
        db.commit()
    except Exception:
        if db is not None:
            try:
                db.rollback()
            except Exception:
                pass
        logger.exception(
            "Failed to persist AI usage for operation '%s'.",
            operation,
        )
    finally:
        if db is not None:
            db.close()
