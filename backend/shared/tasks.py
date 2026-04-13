"""
shared/tasks.py

Central Celery task for triggering AI agents.
All Django apps call this — never call FastAPI directly from a view.

Pattern:
    from shared.tasks import trigger_agent
    trigger_agent.delay("felix", "receipt_uploaded", {"claim_id": str(claim.id), ...})
"""

import httpx
import logging
from celery import shared_task
from django.conf import settings

logger = logging.getLogger(__name__)

AGENT_TIMEOUT = 120  # seconds — agents can take up to 2 minutes


@shared_task(
    name="shared.trigger_agent",
    queue="agents",
    max_retries=3,
    default_retry_delay=10,
    acks_late=True,
)
def trigger_agent(agent_id: str, trigger: str, payload: dict) -> dict:
    """
    Fire-and-forget trigger for any AI agent.
    Sends a POST to the FastAPI agent service and logs the result.

    Args:
        agent_id: felix | lena | aria | petra | nova | hera | plex
        trigger: trigger name matching the agent's Literal type
        payload: dict matching the agent's input schema

    Returns:
        Agent result dict or error dict
    """
    url = f"{settings.AGENT_SERVICE_URL}/agents/{agent_id}/run"
    secret = getattr(settings, "AGENT_SERVICE_SECRET", "dev-secret")

    full_payload = {"trigger": trigger, **payload}

    try:
        with httpx.Client(timeout=AGENT_TIMEOUT) as client:
            response = client.post(
                url,
                json=full_payload,
                headers={
                    "X-Agent-Secret": secret,
                    "Content-Type": "application/json",
                },
            )
            response.raise_for_status()
            result = response.json()
            logger.info(f"[{agent_id.upper()}] trigger={trigger} status={result.get('status', 'unknown')}")
            return result

    except httpx.TimeoutException:
        logger.error(f"[{agent_id.upper()}] Timeout after {AGENT_TIMEOUT}s for trigger={trigger}")
        raise trigger_agent.retry(countdown=30)

    except httpx.HTTPStatusError as e:
        logger.error(f"[{agent_id.upper()}] HTTP {e.response.status_code} for trigger={trigger}: {e.response.text}")
        if e.response.status_code < 500:
            return {"status": "failed", "error": e.response.text}
        raise trigger_agent.retry(countdown=15)

    except Exception as e:
        logger.error(f"[{agent_id.upper()}] Unexpected error: {e}")
        raise trigger_agent.retry(countdown=15)
