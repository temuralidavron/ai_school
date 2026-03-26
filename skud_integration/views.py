from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import DeliveryStatus, SkudEvidenceDispatch
from .permissions import HasInternalApiKey
from .serializers import EvidenceDispatchSerializer, EvidenceIngestSerializer
from .services import SkudEvidenceService


class SkudEvidenceIngestView(APIView):
    permission_classes = [HasInternalApiKey]

    def post(self, request, *args, **kwargs):
        serializer = EvidenceIngestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        dispatch, created = SkudEvidenceService.create_or_get_dispatch(
            serializer.validated_data
        )

        queued = False
        if dispatch.status in (DeliveryStatus.PENDING, DeliveryStatus.RETRY):
            SkudEvidenceService.queue_dispatch(dispatch.id)
            queued = True

        response_status = status.HTTP_201_CREATED if created else status.HTTP_200_OK
        return Response(
            {
                "created": created,
                "queued": queued,
                "dispatch": EvidenceDispatchSerializer(dispatch).data,
            },
            status=response_status,
        )


class SkudEvidenceRetryView(APIView):
    permission_classes = [HasInternalApiKey]

    def post(self, request, dispatch_id: int, *args, **kwargs):
        dispatch = get_object_or_404(SkudEvidenceDispatch, id=dispatch_id)

        if dispatch.status == DeliveryStatus.SENT:
            return Response(
                {"detail": "Bu evidence allaqachon yuborilgan."},
                status=status.HTTP_200_OK,
            )

        if dispatch.status == DeliveryStatus.PROCESSING:
            return Response(
                {"detail": "Bu evidence hozir qayta ishlanmoqda."},
                status=status.HTTP_409_CONFLICT,
            )

        SkudEvidenceDispatch.objects.filter(id=dispatch.id).update(
            status=DeliveryStatus.RETRY,
            next_retry_at=None,
        )
        SkudEvidenceService.queue_dispatch(dispatch.id)
        dispatch.refresh_from_db()

        return Response(
            {
                "queued": True,
                "dispatch": EvidenceDispatchSerializer(dispatch).data,
            },
            status=status.HTTP_202_ACCEPTED,
        )
