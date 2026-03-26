import base64
import mimetypes
from dataclasses import dataclass
from datetime import timedelta, timezone as dt_timezone
from typing import Any

import requests
from django.conf import settings
from django.core.cache import cache
from django.core.exceptions import ImproperlyConfigured
from django.core.files.storage import default_storage
from django.db.models import F
from django.utils import timezone

from .models import DeliveryStatus, SkudEvidenceDispatch


TOKEN_CACHE_KEY = "skud_integration:access_token"


class RetryableSkudError(Exception):
    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.status_code = status_code


class PermanentSkudError(Exception):
    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.status_code = status_code


def get_required_setting(name: str) -> str:
    value = getattr(settings, name, None)
    if not value:
        raise ImproperlyConfigured(f"{name} settingi sozlanmagan.")
    return value


def ensure_aware(value):
    if timezone.is_naive(value):
        return timezone.make_aware(value, timezone.get_current_timezone())
    return value


def compute_delivery_slot(event_time, lesson_start, lesson_end) -> int:
    event_time = ensure_aware(event_time)
    lesson_start = ensure_aware(lesson_start)
    lesson_end = ensure_aware(lesson_end)

    if not lesson_start <= event_time <= lesson_end:
        raise ValueError("event_time dars oralig'ida bo'lishi kerak.")

    midpoint = lesson_start + (lesson_end - lesson_start) / 2
    return 1 if event_time < midpoint else 2


def format_event_time_utc(value) -> str:
    aware_value = ensure_aware(value).astimezone(dt_timezone.utc)
    return aware_value.strftime("%Y-%m-%d %H:%M:%S.%f") + "0"


def build_face_photo_data_uri(face_photo_base64: str = "", face_photo_path: str = "") -> str:
    if face_photo_base64:
        if face_photo_base64.startswith("data:image/"):
            return face_photo_base64
        return f"data:image/png;base64,{face_photo_base64}"

    if not face_photo_path:
        raise PermanentSkudError("Yuborish uchun rasm topilmadi.")

    if not default_storage.exists(face_photo_path):
        raise PermanentSkudError(f"Rasm fayli topilmadi: {face_photo_path}")

    with default_storage.open(face_photo_path, "rb") as file_obj:
        encoded = base64.b64encode(file_obj.read()).decode("ascii")

    mime_type, _ = mimetypes.guess_type(face_photo_path)
    mime_type = mime_type or "image/jpeg"
    return f"data:{mime_type};base64,{encoded}"


class SkudTokenService:
    @staticmethod
    def get_access_token(force_refresh: bool = False) -> str:
        if not force_refresh:
            cached_token = cache.get(TOKEN_CACHE_KEY)
            if cached_token:
                return cached_token

        base_url = get_required_setting("SKUD_BASE_URL").rstrip("/")
        client_id = get_required_setting("SKUD_CLIENT_ID")
        client_secret = get_required_setting("SKUD_CLIENT_SECRET")
        timeout = getattr(settings, "SKUD_REQUEST_TIMEOUT", 20)

        response = requests.post(
            f"{base_url}/api/SkudAuth/Login",
            json={
                "client_id": client_id,
                "client_secret": client_secret,
            },
            timeout=timeout,
        )

        if response.status_code != 200:
            raise RetryableSkudError(
                f"Token olishda xato: {response.status_code} {response.text[:500]}",
                status_code=response.status_code,
            )

        data = response.json()
        access_token = data.get("access_token")
        expires_in = int(data.get("expires_in", 3600))

        if not access_token:
            raise RetryableSkudError("Identity servisi access_token qaytarmadi.")

        cache_ttl = max(expires_in - 60, 60)
        cache.set(TOKEN_CACHE_KEY, access_token, cache_ttl)
        return access_token


@dataclass
class SendResult:
    status_code: int
    detail: str


class SkudEvidenceService:
    @staticmethod
    def create_or_get_dispatch(validated_data: dict[str, Any]):
        lookup = {
            "schedule_id": validated_data["schedule_id"],
            "student_id": validated_data["student_id"],
            "delivery_slot": validated_data["delivery_slot"],
        }

        defaults = {
            "class_room_id": validated_data["class_room_id"],
            "pinfl": validated_data["pinfl"],
            "event_time": validated_data["event_time"],
            "lesson_start": validated_data["lesson_start"],
            "lesson_end": validated_data["lesson_end"],
            "face_photo_base64": validated_data.get("face_photo_base64", ""),
            "face_photo_path": validated_data.get("face_photo_path", ""),
            "payload_snapshot": {
                "classRoomId": validated_data["class_room_id"],
                "pinfl": validated_data["pinfl"],
                "eventTimeUtc": format_event_time_utc(validated_data["event_time"]),
            },
        }

        dispatch, created = SkudEvidenceDispatch.objects.get_or_create(
            **lookup,
            defaults=defaults,
        )

        if not created:
            changed_fields = []

            if not dispatch.face_photo_base64 and validated_data.get("face_photo_base64"):
                dispatch.face_photo_base64 = validated_data["face_photo_base64"]
                changed_fields.append("face_photo_base64")

            if not dispatch.face_photo_path and validated_data.get("face_photo_path"):
                dispatch.face_photo_path = validated_data["face_photo_path"]
                changed_fields.append("face_photo_path")

            if dispatch.status == DeliveryStatus.FAILED:
                dispatch.status = DeliveryStatus.RETRY
                changed_fields.append("status")

            if changed_fields:
                changed_fields.append("updated_at")
                dispatch.save(update_fields=changed_fields)

        return dispatch, created

    @staticmethod
    def build_payload(dispatch: SkudEvidenceDispatch) -> dict[str, Any]:
        return {
            "classRoomId": dispatch.class_room_id,
            "pinfl": dispatch.pinfl,
            "eventTimeUtc": format_event_time_utc(dispatch.event_time),
            "facePhotoBase64": build_face_photo_data_uri(
                face_photo_base64=dispatch.face_photo_base64,
                face_photo_path=dispatch.face_photo_path,
            ),
        }

    @staticmethod
    def mark_processing(dispatch_id: int) -> bool:
        updated = SkudEvidenceDispatch.objects.filter(
            id=dispatch_id,
            status__in=(DeliveryStatus.PENDING, DeliveryStatus.RETRY),
        ).update(
            status=DeliveryStatus.PROCESSING,
            attempt_count=F("attempt_count") + 1,
            last_error="",
        )
        return bool(updated)

    @staticmethod
    def mark_sent(dispatch_id: int, status_code: int) -> None:
        SkudEvidenceDispatch.objects.filter(id=dispatch_id).update(
            status=DeliveryStatus.SENT,
            last_http_status=status_code,
            last_error="",
            next_retry_at=None,
            external_sent_at=timezone.now(),
        )

    @staticmethod
    def mark_retry(
        dispatch_id: int,
        error: str,
        countdown: int,
        status_code: int | None = None,
    ) -> None:
        SkudEvidenceDispatch.objects.filter(id=dispatch_id).update(
            status=DeliveryStatus.RETRY,
            last_http_status=status_code,
            last_error=error[:2000],
            next_retry_at=timezone.now() + timedelta(seconds=countdown),
        )

    @staticmethod
    def mark_failed(
        dispatch_id: int,
        error: str,
        status_code: int | None = None,
    ) -> None:
        SkudEvidenceDispatch.objects.filter(id=dispatch_id).update(
            status=DeliveryStatus.FAILED,
            last_http_status=status_code,
            last_error=error[:2000],
            next_retry_at=None,
        )

    @staticmethod
    def send(dispatch: SkudEvidenceDispatch, force_refresh: bool = False) -> SendResult:
        base_url = get_required_setting("SKUD_BASE_URL").rstrip("/")
        timeout = getattr(settings, "SKUD_REQUEST_TIMEOUT", 20)
        token = SkudTokenService.get_access_token(force_refresh=force_refresh)
        payload = SkudEvidenceService.build_payload(dispatch)

        response = requests.post(
            f"{base_url}/api/skud-box/v1/attendance/evidence",
            json=payload,
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
            },
            timeout=timeout,
        )

        if response.status_code == 200:
            SkudEvidenceService.mark_sent(dispatch.id, status_code=200)
            return SendResult(status_code=200, detail="Evidence muvaffaqiyatli yuborildi.")

        if response.status_code in (401, 403):
            if force_refresh:
                raise PermanentSkudError(
                    f"Token yangilangandan keyin ham ruxsat yo'q: {response.status_code}",
                    status_code=response.status_code,
                )
            cache.delete(TOKEN_CACHE_KEY)
            return SkudEvidenceService.send(dispatch, force_refresh=True)

        if response.status_code == 400:
            raise PermanentSkudError(
                f"SKUD 400 qaytardi: {response.text[:500]}",
                status_code=400,
            )

        if response.status_code >= 500:
            raise RetryableSkudError(
                f"SKUD server xatosi: {response.status_code} {response.text[:500]}",
                status_code=response.status_code,
            )

        raise PermanentSkudError(
            f"Kutilmagan javob: {response.status_code} {response.text[:500]}",
            status_code=response.status_code,
        )

    @staticmethod
    def queue_dispatch(dispatch_id: int) -> None:
        from .tasks import deliver_skud_evidence

        deliver_skud_evidence.delay(dispatch_id)
