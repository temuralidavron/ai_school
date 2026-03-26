from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="SkudEvidenceDispatch",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("schedule_id", models.BigIntegerField(db_index=True)),
                ("student_id", models.BigIntegerField(db_index=True)),
                ("class_room_id", models.BigIntegerField(db_index=True)),
                ("pinfl", models.CharField(db_index=True, max_length=14)),
                ("delivery_slot", models.PositiveSmallIntegerField()),
                ("event_time", models.DateTimeField()),
                ("lesson_start", models.DateTimeField()),
                ("lesson_end", models.DateTimeField()),
                ("face_photo_path", models.CharField(blank=True, max_length=512)),
                ("face_photo_base64", models.TextField(blank=True)),
                ("status", models.CharField(choices=[("pending", "Pending"), ("processing", "Processing"), ("retry", "Retry"), ("sent", "Sent"), ("failed", "Failed")], db_index=True, default="pending", max_length=16)),
                ("attempt_count", models.PositiveIntegerField(default=0)),
                ("last_http_status", models.PositiveSmallIntegerField(blank=True, null=True)),
                ("last_error", models.TextField(blank=True)),
                ("next_retry_at", models.DateTimeField(blank=True, null=True)),
                ("external_sent_at", models.DateTimeField(blank=True, null=True)),
                ("payload_snapshot", models.JSONField(blank=True, default=dict)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
            options={
                "ordering": ("-created_at",),
            },
        ),
        migrations.AddConstraint(
            model_name="skudevidencedispatch",
            constraint=models.UniqueConstraint(
                fields=("schedule_id", "student_id", "delivery_slot"),
                name="uniq_skud_dispatch_per_student_schedule_slot",
            ),
        ),
        migrations.AddIndex(
            model_name="skudevidencedispatch",
            index=models.Index(fields=["schedule_id", "student_id"], name="skud_integr_schedul_3eb9ff_idx"),
        ),
        migrations.AddIndex(
            model_name="skudevidencedispatch",
            index=models.Index(fields=["status", "next_retry_at"], name="skud_integr_status_1bf13f_idx"),
        ),
    ]

