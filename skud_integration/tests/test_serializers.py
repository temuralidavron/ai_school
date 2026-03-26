from datetime import datetime
from zoneinfo import ZoneInfo

from django.test import SimpleTestCase

from skud_integration.serializers import EvidenceIngestSerializer


class EvidenceIngestSerializerTests(SimpleTestCase):
    def test_assigns_first_slot_for_first_half_of_lesson(self):
        tz = ZoneInfo("Asia/Tashkent")
        serializer = EvidenceIngestSerializer(
            data={
                "schedule_id": 1,
                "student_id": 2,
                "class_room_id": 18,
                "pinfl": "61810096710050",
                "event_time": datetime(2026, 3, 17, 9, 0, tzinfo=tz),
                "lesson_start": datetime(2026, 3, 17, 8, 50, tzinfo=tz),
                "lesson_end": datetime(2026, 3, 17, 9, 35, tzinfo=tz),
                "face_photo_base64": "ZmFrZQ==",
            }
        )

        self.assertTrue(serializer.is_valid(), serializer.errors)
        self.assertEqual(serializer.validated_data["delivery_slot"], 1)

    def test_requires_numeric_pinfl(self):
        tz = ZoneInfo("Asia/Tashkent")
        serializer = EvidenceIngestSerializer(
            data={
                "schedule_id": 1,
                "student_id": 2,
                "class_room_id": 18,
                "pinfl": "ABC",
                "event_time": datetime(2026, 3, 17, 9, 0, tzinfo=tz),
                "lesson_start": datetime(2026, 3, 17, 8, 50, tzinfo=tz),
                "lesson_end": datetime(2026, 3, 17, 9, 35, tzinfo=tz),
                "face_photo_base64": "ZmFrZQ==",
            }
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("pinfl", serializer.errors)

