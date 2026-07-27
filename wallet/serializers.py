from rest_framework import serializers
from .models import Wallet, Transaction
from decimal import Decimal


class WalletSerializer(serializers.ModelSerializer):
    player_display_name = serializers.CharField(
        source='player.display_name', read_only=True
    )

    class Meta:
        model = Wallet
        fields = [
            'id', 'player_display_name', 'balance',
            'currency', 'is_frozen', 'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'balance', 'currency',
            'is_frozen', 'created_at', 'updated_at'
        ]


class DepositSerializer(serializers.Serializer):
    amount = serializers.DecimalField(
        max_digits=12, decimal_places=2,
        min_value=Decimal('0.01')
    )
    idempotency_key = serializers.CharField(
        max_length=255, required=False, allow_blank=True
    )
    description = serializers.CharField(
        max_length=255, required=False, default='Deposit'
    )


class DebitSerializer(serializers.Serializer):
    amount = serializers.DecimalField(
        max_digits=12, decimal_places=2,
        min_value=Decimal('0.01')
    )
    transaction_type = serializers.ChoiceField(
        choices=[
            ('withdrawal', 'Withdrawal'),
            ('entry_fee', 'Game Entry Fee'),
        ]
    )
    idempotency_key = serializers.CharField(
        max_length=255, required=False, allow_blank=True
    )
    description = serializers.CharField(
        max_length=255, required=False, default=''
    )


class TransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Transaction
        fields = [
            'id', 'transaction_type', 'amount',
            'balance_before', 'balance_after', 'status',
            'idempotency_key', 'description', 'reference_id',
            'created_at'
        ]
        read_only_fields = fields  # Transactions are immutable
