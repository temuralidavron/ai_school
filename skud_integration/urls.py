from django.urls import path

from .views import SkudEvidenceIngestView, SkudEvidenceRetryView


urlpatterns = [
    path("skud/evidence/", SkudEvidenceIngestView.as_view(), name="skud-evidence-ingest"),
    path(
        "skud/evidence/<int:dispatch_id>/retry/",
        SkudEvidenceRetryView.as_view(),
        name="skud-evidence-retry",
    ),
]

