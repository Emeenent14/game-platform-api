import uuid
from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator
from decimal import Decimal


class Wallet(models.Model):
    """
    Player's wallet. The balance field is the source of truth,
    but it MUST only be modified via atomic operations to prevent
    race conditions (double-spend, negative balance).
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    player = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='wallet'
    )
    balance = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))]
    )
    currency = models.CharField(max_length=3, default='USD')
    is_frozen = models.BooleanField(
        default=False,
        help_text="Frozen wallets cannot process any transactions."
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'wallets'

    def __str__(self):
        return f"{self.player.display_name}: {self.currency} {self.balance}"


class Transaction(models.Model):
    """
    Immutable transaction ledger. Transactions are NEVER updated or deleted.
    This is the append-only log pattern from functional programming —
    the wallet balance can always be reconstructed by replaying transactions.
    """
    class TransactionType(models.TextChoices):
        DEPOSIT = 'deposit', 'Deposit'
        WITHDRAWAL = 'withdrawal', 'Withdrawal'
        PRIZE = 'prize', 'Prize Winnings'
        ENTRY_FEE = 'entry_fee', 'Game Entry Fee'
        REFUND = 'refund', 'Refund'

    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending'
        COMPLETED = 'completed', 'Completed'
        FAILED = 'failed', 'Failed'
        REVERSED = 'reversed', 'Reversed'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    wallet = models.ForeignKey(
        Wallet,
        on_delete=models.PROTECT,  # Never delete a wallet that has transactions
        related_name='transactions'
    )
    transaction_type = models.CharField(
        max_length=20,
        choices=TransactionType.choices
    )
    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))]
    )
    balance_before = models.DecimalField(max_digits=12, decimal_places=2)
    balance_after = models.DecimalField(max_digits=12, decimal_places=2)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.COMPLETED
    )
    # IDEMPOTENCY KEY — prevents duplicate transactions
    idempotency_key = models.CharField(
        max_length=255,
        unique=True,
        null=True,
        blank=True,
        help_text="Client-provided key to prevent duplicate transactions."
    )
    description = models.CharField(max_length=255, blank=True, default='')
    reference_id = models.CharField(
        max_length=255, blank=True, default='',
        help_text="External reference (e.g., payment gateway ID)"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'transactions'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['wallet', '-created_at'], name='idx_wallet_txn_date'),
            models.Index(fields=['transaction_type'], name='idx_txn_type'),
            models.Index(fields=['idempotency_key'], name='idx_idempotency'),
        ]

    def __str__(self):
        return f"{self.transaction_type}: {self.amount} ({self.status})"