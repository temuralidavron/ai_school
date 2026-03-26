from django.contrib import admin
from django.urls import include, path

from .views import healthcheck


urlpatterns = [
    path("health/", healthcheck, name="healthcheck"),
    path("admin/", admin.site.urls),
    path("api/", include("skud_integration.urls")),
]
