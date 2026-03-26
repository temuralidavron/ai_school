from rest_framework import serializers

from .models import SkudEvidenceDispatch
from .services import compute_delivery_slot


class EvidenceIngestSerializer(serializers.Serializer):
    schedule_id = serializers.IntegerField(min_value=1)
    student_id = serializers.IntegerField(min_value=1)
    class_room_id = serializers.IntegerField(min_value=1)
    pinfl = serializers.CharField(min_length=14, max_length=14)
    event_time = serializers.DateTimeField()
    lesson_start = serializers.DateTimeField()
    lesson_end = serializers.DateTimeField()
    face_photo_base64 = serializers.CharField(required=False, allow_blank=True)
    face_photo_path = serializers.CharField(required=False, allow_blank=True, max_length=512)

    def validate_pinfl(self, value: str) -> str:
        if not value.isdigit():
            raise serializers.ValidationError("pinfl faqat raqamlardan iborat bo'lishi kerak.")
        return value

    def validate(self, attrs):
        face_photo_base64 = attrs.get("face_photo_base64", "")
        face_photo_path = attrs.get("face_photo_path", "")

        if not face_photo_base64 and not face_photo_path:
            raise serializers.ValidationError(
                "face_photo_base64 yoki face_photo_path yuborilishi kerak."
            )

        if attrs["lesson_end"] <= attrs["lesson_start"]:
            raise serializers.ValidationError(
                "lesson_end qiymati lesson_start dan katta bo'lishi kerak."
            )

        if not attrs["lesson_start"] <= attrs["event_time"] <= attrs["lesson_end"]:
            raise serializers.ValidationError(
                "event_time dars oralig'ida bo'lishi kerak."
            )

        attrs["delivery_slot"] = compute_delivery_slot(
            event_time=attrs["event_time"],
            lesson_start=attrs["lesson_start"],
            lesson_end=attrs["lesson_end"],
        )
        return attrs


class EvidenceDispatchSerializer(serializers.ModelSerializer):
    class Meta:
        model = SkudEvidenceDispatch
        fields = (
            "id",
            "schedule_id",
            "student_id",
            "class_room_id",
            "pinfl",
            "delivery_slot",
            "event_time",
            "lesson_start",
            "lesson_end",
            "status",
            "attempt_count",
            "last_http_status",
            "last_error",
            "next_retry_at",
            "external_sent_at",
            "created_at",
            "updated_at",
        )

