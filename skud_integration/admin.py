from django.contrib import admin

from .models import SkudEvidenceDispatch


@admin.register(SkudEvidenceDispatch)
class SkudEvidenceDispatchAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "schedule_id",
        "student_id",
        "delivery_slot",
        "status",
        "attempt_count",
        "last_http_status",
        "external_sent_at",
        "created_at",
    )
    list_filter = ("status", "delivery_slot", "last_http_status")
    search_fields = ("pinfl", "schedule_id", "student_id")
    readonly_fields = ("payload_snapshot", "created_at", "updated_at", "external_sent_at")

