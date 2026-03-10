from rest_framework import serializers
from .models import TransferRequest, EscrowLedger

class EscrowLedgerSerializer(serializers.ModelSerializer):
    class Meta:
        model = EscrowLedger
        fields = ('id', 'amount_deposited', 'status', 'funded_at', 'released_at')
        read_only_fields = fields

class TransferRequestSerializer(serializers.ModelSerializer):
    escrow = EscrowLedgerSerializer(read_only=True)
    sender_username = serializers.CharField(source='sender.username', read_only=True)
    middleman_username = serializers.CharField(source='middleman.username', read_only=True)

    class Meta:
        model = TransferRequest
        fields = (
            'id', 'sender', 'sender_username', 'middleman', 'middleman_username',
            'amount', 'currency', 'destination_country', 'receiver_bank_details',
            'status', 'created_at', 'updated_at', 'escrow'
        )
        read_only_fields = ('id', 'sender', 'middleman', 'status', 'escrow', 'created_at', 'updated_at')

    def create(self, validated_data):
        user = self.context['request'].user
        transfer = TransferRequest.objects.create(sender=user, **validated_data)
        EscrowLedger.objects.create(transfer=transfer, status=EscrowLedger.Status.PENDING)
        return transfer
