from rest_framework import generics, status
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.db import transaction
from django.db.models import F
from .models import Wallet, Transaction
from .serializers import (
    WalletSerializer, DepositSerializer,
    DebitSerializer, TransactionSerializer
)


class WalletDetailView(generics.RetrieveAPIView):
    """
    GET /api/wallet/
    Returns the authenticated player's wallet.
    """
    serializer_class = WalletSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        wallet, _ = Wallet.objects.get_or_create(
            player=self.request.user
        )
        return wallet


class DepositView(APIView):
    """
    POST /api/wallet/deposit/

    Race-condition-safe deposit with idempotency support.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = DepositSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        amount = serializer.validated_data['amount']
        idempotency_key = serializer.validated_data.get('idempotency_key')
        description = serializer.validated_data.get('description', 'Deposit')

        # ─── IDEMPOTENCY CHECK ───
        # If client retries with the same key, return the original result
        # instead of processing a duplicate deposit.
        if idempotency_key:
            existing = Transaction.objects.filter(
                idempotency_key=idempotency_key
            ).first()
            if existing:
                return Response(
                    TransactionSerializer(existing).data,
                    status=status.HTTP_200_OK
                )

        # ─── ATOMIC TRANSACTION WITH ROW-LEVEL LOCK ───
        # select_for_update() acquires a Postgres row-level lock.
        # Other transactions trying to update this wallet will WAIT
        # until this transaction commits or rolls back.
        with transaction.atomic():
            wallet = (
                Wallet.objects
                .select_for_update()  # <-- ROW LOCK
                .get(player=request.user)
            )

            if wallet.is_frozen:
                return Response(
                    {"error": "Wallet is frozen. Contact support."},
                    status=status.HTTP_403_FORBIDDEN
                )

            balance_before = wallet.balance

            # F() expression update — happens at the database level,
            # not in Python. Even without select_for_update, this prevents
            # lost updates because it's a single atomic SQL UPDATE.
            wallet.balance = F('balance') + amount
            wallet.save(update_fields=['balance', 'updated_at'])

            # Refresh from DB to get the actual new balance
            # (F() expressions make the Python value a deferred expression)
            wallet.refresh_from_db()

            txn = Transaction.objects.create(
                wallet=wallet,
                transaction_type=Transaction.TransactionType.DEPOSIT,
                amount=amount,
                balance_before=balance_before,
                balance_after=wallet.balance,
                idempotency_key=idempotency_key or None,
                description=description,
            )

        return Response(
            TransactionSerializer(txn).data,
            status=status.HTTP_201_CREATED
        )


class DebitView(APIView):
    """
    POST /api/wallet/debit/

    Race-condition-safe debit. This is the MOST IMPORTANT view in the app.
    It demonstrates:
    1. select_for_update() — row-level locking
    2. Atomic transactions
    3. Balance validation under lock
    4. Idempotency
    5. Immutable transaction log
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = DebitSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        amount = serializer.validated_data['amount']
        txn_type = serializer.validated_data['transaction_type']
        idempotency_key = serializer.validated_data.get('idempotency_key')
        description = serializer.validated_data.get('description', '')

        # Idempotency check
        if idempotency_key:
            existing = Transaction.objects.filter(
                idempotency_key=idempotency_key
            ).first()
            if existing:
                return Response(
                    TransactionSerializer(existing).data,
                    status=status.HTTP_200_OK
                )

        with transaction.atomic():
            wallet = (
                Wallet.objects
                .select_for_update()
                .get(player=request.user)
            )

            if wallet.is_frozen:
                return Response(
                    {"error": "Wallet is frozen."},
                    status=status.HTTP_403_FORBIDDEN
                )

            # ─── CRITICAL: Check balance UNDER THE LOCK ───
            # Without select_for_update, two concurrent requests could both
            # read balance=100, both pass the check, both debit 80,
            # resulting in balance=-60. The lock serializes access.
            if wallet.balance < amount:
                return Response(
                    {
                        "error": "Insufficient funds.",
                        "available": str(wallet.balance),
                        "requested": str(amount),
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            balance_before = wallet.balance
            wallet.balance = F('balance') - amount
            wallet.save(update_fields=['balance', 'updated_at'])
            wallet.refresh_from_db()

            txn = Transaction.objects.create(
                wallet=wallet,
                transaction_type=txn_type,
                amount=amount,
                balance_before=balance_before,
                balance_after=wallet.balance,
                idempotency_key=idempotency_key or None,
                description=description,
            )

        return Response(
            TransactionSerializer(txn).data,
            status=status.HTTP_201_CREATED
        )


class TransactionHistoryView(generics.ListAPIView):
    """
    GET /api/wallet/transactions/?type=deposit&status=completed
    Paginated, filterable transaction history.
    """
    serializer_class = TransactionSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = Transaction.objects.filter(
            wallet__player=self.request.user
        ).select_related('wallet')  # <-- avoid N+1

        # Manual filtering (or use django-filter for more complex cases)
        txn_type = self.request.query_params.get('type')
        if txn_type:
            qs = qs.filter(transaction_type=txn_type)

        txn_status = self.request.query_params.get('status')
        if txn_status:
            qs = qs.filter(status=txn_status)

        return qs
