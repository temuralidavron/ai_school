from django.conf import settings
from rest_framework.permissions import BasePermission


class HasInternalApiKey(BasePermission):
    message = "Internal API key noto'g'ri yoki yuborilmagan."

    def has_permission(self, request, view) -> bool:
        configured_key = getattr(settings, "SKUD_INTERNAL_API_KEY", "")

        if not configured_key:
            return bool(getattr(settings, "DEBUG", False))

        request_key = request.headers.get("X-Internal-API-Key", "")
        return request_key == configured_key

