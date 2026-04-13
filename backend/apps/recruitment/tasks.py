"""apps/recruitment/tasks.py — Celery tasks for recruitment. Triggers ARIA."""

import logging
from celery import shared_task

logger = logging.getLogger(__name__)


@shared_task(name="recruitment.on_cv_uploaded", queue="agents")
def on_cv_uploaded(application_id: str):
    """
    Fired when HR uploads a CV. Pre-extracts CV text, then triggers ARIA.
    ARIA receives clean text — never raw PDF bytes.
    """
    from apps.recruitment.models import Application
    from shared.tasks import trigger_agent

    try:
        app = Application.objects.select_related("job").get(id=application_id)
    except Application.DoesNotExist:
        logger.error(f"[RECRUITMENT] application {application_id} not found")
        return

    if app.cv_storage_path and not app.cv_text:
        try:
            cv_text = _extract_cv_text(app.cv_storage_path)
            app.cv_text = cv_text
            app.save(update_fields=["cv_text"])
        except Exception as e:
            logger.error(f"[RECRUITMENT] CV text extraction failed: {e}")

    trigger_agent.delay(
        "aria",
        "cv_uploaded",
        {
            "application_id": str(app.id),
            "job_id": str(app.job.id),
            "cv_text": app.cv_text,
            "candidate_name": app.candidate_name,
            "candidate_email": app.candidate_email,
        }
    )
    logger.info(f"[RECRUITMENT] ARIA triggered for application {application_id}")


def _extract_cv_text(storage_path: str) -> str:
    """Download PDF from Supabase Storage and extract text via pypdf."""
    import io
    try:
        import pypdf
    except ImportError:
        logger.warning("[RECRUITMENT] pypdf not installed — CV text extraction skipped")
        return ""

    from core.supabase_client import get_supabase_client
    client = get_supabase_client()
    try:
        data = client.storage.from_("cv-uploads").download(storage_path)
        reader = pypdf.PdfReader(io.BytesIO(data))
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    except Exception as e:
        logger.error(f"[RECRUITMENT] PDF extraction error: {e}")
        return ""
