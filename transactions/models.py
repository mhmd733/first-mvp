import uuid
from django.db import models
from django.conf import settings
from simple_history.models import HistoricalRecords

class TransferRequest(models.Model):
    class Status(models.TextChoices):
        PENDING_FUNDING = 'PENDING_FUNDING', 'Pending Funding'
        AWAITING_MIDDLEMAN = 'AWAITING_MIDDLEMAN', 'Awaiting Middleman'
        MIDDLEMAN_ACCEPTED = 'MIDDLEMAN_ACCEPTED', 'Middleman Accepted'
        RECEIVER_CONFIRMED = 'RECEIVER_CONFIRMED', 'Receiver Confirmed'
        COMPLETED = 'COMPLETED', 'Completed'
        CANCELLED = 'CANCELLED', 'Cancelled'
        DISPUTED = 'DISPUTED', 'Disputed'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='sent_transfers')
    middleman = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='handled_jobs')
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=3, default='USD')
    destination_country = models.CharField(max_length=50)
    receiver_bank_details = models.JSONField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING_FUNDING)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    history = HistoricalRecords()

    def __str__(self):
        return f"{self.id} - {self.status}"

class EscrowLedger(models.Model):
    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        FUNDED = 'FUNDED', 'Funded'
        RELEASED = 'RELEASED', 'Released'
        REFUNDED = 'REFUNDED', 'Refunded'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    transfer = models.OneToOneField(TransferRequest, on_delete=models.CASCADE, related_name='escrow')
    amount_deposited = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    status = models.CharField(max_length=15, choices=Status.choices, default=Status.PENDING)
    
    funded_at = models.DateTimeField(null=True, blank=True)
    released_at = models.DateTimeField(null=True, blank=True)
    history = HistoricalRecords()

    def __str__(self):
        return f"Escrow {self.id} for {self.transfer.id}"
