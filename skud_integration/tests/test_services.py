from datetime import datetime
from unittest.mock import Mock, patch
from zoneinfo import ZoneInfo

from django.core.cache import cache
from django.test import SimpleTestCase, override_settings

from skud_integration.services import (
    SkudTokenService,
    build_face_photo_data_uri,
    compute_delivery_slot,
    format_event_time_utc,
)


class SlotCalculationTests(SimpleTestCase):
    def test_second_half_returns_slot_two(self):
        tz = ZoneInfo("Asia/Tashkent")
        result = compute_delivery_slot(
            event_time=datetime(2026, 3, 17, 9, 20, tzinfo=tz),
            lesson_start=datetime(2026, 3, 17, 8, 50, tzinfo=tz),
            lesson_end=datetime(2026, 3, 17, 9, 35, tzinfo=tz),
        )

        self.assertEqual(result, 2)

    def test_event_time_is_formatted_in_utc(self):
        tz = ZoneInfo("Asia/Tashkent")
        value = format_event_time_utc(datetime(2026, 3, 17, 9, 2, 31, tzinfo=tz))
        self.assertTrue(value.startswith("2026-03-17 04:02:31."))


class FacePhotoTests(SimpleTestCase):
    def test_existing_data_uri_is_returned_as_is(self):
        data_uri = "data:image/png;base64,ZmFrZQ=="
        self.assertEqual(build_face_photo_data_uri(face_photo_base64=data_uri), data_uri)


@override_settings(
    SKUD_BASE_URL="https://edu.devel.uz",
    SKUD_CLIENT_ID="faceid",
    SKUD_CLIENT_SECRET="secret",
)
class TokenServiceTests(SimpleTestCase):
    def setUp(self):
        cache.clear()

    @patch("skud_integration.services.requests.post")
    def test_token_is_cached(self, mock_post):
        response = Mock(status_code=200)
        response.json.return_value = {
            "access_token": "cached-token",
            "expires_in": 3600,
        }
        mock_post.return_value = response

        token1 = SkudTokenService.get_access_token()
        token2 = SkudTokenService.get_access_token()

        self.assertEqual(token1, "cached-token")
        self.assertEqual(token2, "cached-token")
        self.assertEqual(mock_post.call_count, 1)

