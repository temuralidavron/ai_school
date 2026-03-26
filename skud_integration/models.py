from django.db import models


class DeliveryStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    PROCESSING = "processing", "Processing"
    RETRY = "retry", "Retry"
    SENT = "sent", "Sent"
    FAILED = "failed", "Failed"


class SkudEvidenceDispatch(models.Model):
    schedule_id = models.BigIntegerField(db_index=True)
    student_id = models.BigIntegerField(db_index=True)
    class_room_id = models.BigIntegerField(db_index=True)
    pinfl = models.CharField(max_length=14, db_index=True)
    delivery_slot = models.PositiveSmallIntegerField()

    event_time = models.DateTimeField()
    lesson_start = models.DateTimeField()
    lesson_end = models.DateTimeField()

    face_photo_path = models.CharField(max_length=512, blank=True)
    face_photo_base64 = models.TextField(blank=True)

    status = models.CharField(
        max_length=16,
        choices=DeliveryStatus.choices,
        default=DeliveryStatus.PENDING,
        db_index=True,
    )
    attempt_count = models.PositiveIntegerField(default=0)
    last_http_status = models.PositiveSmallIntegerField(null=True, blank=True)
    last_error = models.TextField(blank=True)
    next_retry_at = models.DateTimeField(null=True, blank=True)
    external_sent_at = models.DateTimeField(null=True, blank=True)

    payload_snapshot = models.JSONField(default=dict, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-created_at",)
        constraints = [
            models.UniqueConstraint(
                fields=("schedule_id", "student_id", "delivery_slot"),
                name="uniq_skud_dispatch_per_student_schedule_slot",
            )
        ]
        indexes = [
            models.Index(fields=("schedule_id", "student_id")),
            models.Index(fields=("status", "next_retry_at")),
        ]

    def __str__(self) -> str:
        return (
            f"SkudEvidenceDispatch("
            f"schedule_id={self.schedule_id}, "
            f"student_id={self.student_id}, "
            f"slot={self.delivery_slot}, "
            f"status={self.status})"
        )

