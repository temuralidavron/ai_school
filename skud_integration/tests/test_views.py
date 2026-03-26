from unittest.mock import patch

from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from skud_integration.models import SkudEvidenceDispatch


@override_settings(SKUD_INTERNAL_API_KEY="internal-secret")
class SkudEvidenceViewTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.url = "/api/skud/evidence/"
        self.payload = {
            "schedule_id": 1,
            "student_id": 2,
            "class_room_id": 18,
            "pinfl": "61810096710050",
            "event_time": "2026-03-17T09:00:00+05:00",
            "lesson_start": "2026-03-17T08:50:00+05:00",
            "lesson_end": "2026-03-17T09:35:00+05:00",
            "face_photo_base64": "ZmFrZQ==",
        }

    def test_rejects_request_without_internal_api_key(self):
        response = self.client.post(self.url, self.payload, format="json")

        self.assertEqual(response.status_code, 403)

    @patch("skud_integration.views.SkudEvidenceService.queue_dispatch")
    def test_creates_dispatch_with_internal_api_key(self, mock_queue_dispatch):
        response = self.client.post(
            self.url,
            self.payload,
            format="json",
            HTTP_X_INTERNAL_API_KEY="internal-secret",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(SkudEvidenceDispatch.objects.count(), 1)
        dispatch = SkudEvidenceDispatch.objects.get()
        self.assertEqual(dispatch.delivery_slot, 1)
        mock_queue_dispatch.assert_called_once_with(dispatch.id)

