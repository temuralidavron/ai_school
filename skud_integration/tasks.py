from datetime import timedelta

import requests
from celery import shared_task
from django.utils import timezone

from .models import DeliveryStatus, SkudEvidenceDispatch
from .services import PermanentSkudError, RetryableSkudError, SkudEvidenceService


@shared_task(bind=True, max_retries=6)
def deliver_skud_evidence(self, dispatch_id: int):
    if not SkudEvidenceService.mark_processing(dispatch_id):
        return {"detail": "Dispatch allaqachon yuborilgan yoki qayta ishlanmoqda."}

    dispatch = SkudEvidenceDispatch.objects.get(id=dispatch_id)

    try:
        result = SkudEvidenceService.send(dispatch)
        return {"detail": result.detail, "status_code": result.status_code}
    except (RetryableSkudError, requests.ConnectionError, requests.Timeout) as exc:
        countdown = min(60 * (2 ** self.request.retries), 900)
        retry_at = timezone.now() + timedelta(seconds=countdown)
        message = f"{exc}. Keyingi urinib ko'rish vaqti: {retry_at.isoformat()}"

        SkudEvidenceService.mark_retry(
            dispatch_id=dispatch_id,
            error=message,
            countdown=countdown,
            status_code=getattr(exc, "status_code", None),
        )
        raise self.retry(exc=exc, countdown=countdown)
    except PermanentSkudError as exc:
        SkudEvidenceService.mark_failed(
            dispatch_id=dispatch_id,
            error=str(exc),
            status_code=getattr(exc, "status_code", None),
        )
        return {"detail": str(exc), "status": DeliveryStatus.FAILED}
    except Exception as exc:
        SkudEvidenceService.mark_failed(
            dispatch_id=dispatch_id,
            error=str(exc),
        )
        raise

