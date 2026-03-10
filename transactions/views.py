from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import PermissionDenied
from django.utils import timezone
from django.db import transaction
from django.db.models import Q
from .models import TransferRequest, EscrowLedger
from .serializers import TransferRequestSerializer

class TransferRequestViewSet(viewsets.ModelViewSet):
    serializer_class = TransferRequestSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.role == 'SENDER':
            return TransferRequest.objects.filter(sender=user)
        elif user.role == 'MIDDLEMAN':
            return TransferRequest.objects.filter(
                Q(status=TransferRequest.Status.AWAITING_MIDDLEMAN) | 
                Q(middleman=user)
            )
        return TransferRequest.objects.none()

    @action(detail=False, methods=['get'], url_path='available')
    def available_jobs(self, request):
        if request.user.role != 'MIDDLEMAN':
            raise PermissionDenied("Only middlemen can view available jobs.")
        qs = TransferRequest.objects.filter(status=TransferRequest.Status.AWAITING_MIDDLEMAN)
        return Response(self.get_serializer(qs, many=True).data)

    @action(detail=False, methods=['get'], url_path='my-jobs')
    def my_jobs(self, request):
        if request.user.role != 'MIDDLEMAN':
            raise PermissionDenied("Only middlemen can view their jobs.")
        qs = TransferRequest.objects.filter(middleman=request.user)
        return Response(self.get_serializer(qs, many=True).data)

    def perform_create(self, serializer):
        if self.request.user.role != 'SENDER':
            raise PermissionDenied("Only senders can create transfer requests.")
        serializer.save()

    @action(detail=True, methods=['post'], url_path='mock-fund')
    def mock_fund(self, request, pk=None):
        """Simulates a Sender depositing funds into Escrow"""
        with transaction.atomic():
            transfer = self.get_object()
            if transfer.sender != request.user:
                raise PermissionDenied("Not your transfer.")
            if transfer.status != TransferRequest.Status.PENDING_FUNDING:
                return Response({"detail": "Transfer is not pending funding."}, status=status.HTTP_400_BAD_REQUEST)
            
            escrow = transfer.escrow
            escrow.amount_deposited = transfer.amount
            escrow.status = EscrowLedger.Status.FUNDED
            escrow.funded_at = timezone.now()
            escrow.save()
            
            transfer.status = TransferRequest.Status.AWAITING_MIDDLEMAN
            transfer.save()
            return Response(self.get_serializer(transfer).data)

    @action(detail=True, methods=['post'], url_path='accept')
    def accept_job(self, request, pk=None):
        """Middleman accepts a funded job"""
        if request.user.role != 'MIDDLEMAN':
            raise PermissionDenied("Only middlemen can accept jobs.")
        
        with transaction.atomic():
            transfer = TransferRequest.objects.select_for_update().get(pk=pk)
            if transfer.status != TransferRequest.Status.AWAITING_MIDDLEMAN:
                return Response({"detail": "Job is not available for acceptance."}, status=status.HTTP_400_BAD_REQUEST)
            if transfer.sender == request.user:
                raise PermissionDenied("Cannot accept your own transfer.")

            transfer.middleman = request.user
            transfer.status = TransferRequest.Status.MIDDLEMAN_ACCEPTED
            transfer.save()
            return Response(self.get_serializer(transfer).data)

    @action(detail=True, methods=['post'], url_path='confirm-receipt')
    def confirm_receipt(self, request, pk=None):
        """Sender confirms receiver got the money, triggering escrow release"""
        with transaction.atomic():
            transfer = self.get_object()
            if transfer.sender != request.user:
                raise PermissionDenied("Only sender can confirm.")
            if transfer.status != TransferRequest.Status.MIDDLEMAN_ACCEPTED:
                return Response({"detail": "Middleman has not accepted yet."}, status=status.HTTP_400_BAD_REQUEST)

            transfer.status = TransferRequest.Status.RECEIVER_CONFIRMED
            transfer.save()

            # Now release escrow
            escrow = transfer.escrow
            escrow.status = EscrowLedger.Status.RELEASED
            escrow.released_at = timezone.now()
            escrow.save()
            
            transfer.status = TransferRequest.Status.COMPLETED
            transfer.save()
            return Response(self.get_serializer(transfer).data)
