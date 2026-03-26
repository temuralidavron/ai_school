from django.core.management.base import BaseCommand
from django.utils import timezone

from skud_integration.models import DeliveryStatus, SkudEvidenceDispatch
from skud_integration.services import SkudEvidenceService


class Command(BaseCommand):
    help = "Retry vaqti kelgan SKUD dispatch yozuvlarini qayta navbatga qo'yadi."

    def handle(self, *args, **options):
        due_dispatches = SkudEvidenceDispatch.objects.filter(
            status=DeliveryStatus.RETRY,
            next_retry_at__lte=timezone.now(),
        ).only("id")

        count = 0
        for dispatch in due_dispatches:
            SkudEvidenceService.queue_dispatch(dispatch.id)
            count += 1

        self.stdout.write(
            self.style.SUCCESS(f"{count} ta dispatch qayta navbatga qo'yildi.")
        )

