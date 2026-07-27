from decimal import Decimal
from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework import status
from wallet.models import Wallet, Transaction

Player = get_user_model()


class WalletAPITest(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.player = Player.objects.create_user(
            username='testplayer',
            password='testpass123!',
            display_name='TestPlayer'
        )
        self.wallet = Wallet.objects.create(player=self.player)

        # Get JWT token
        response = self.client.post('/api/auth/token/', {
            'username': 'testplayer',
            'password': 'testpass123!',
        })
        self.token = response.data['access']
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.token}')

    def test_deposit_increases_balance(self):
        response = self.client.post('/api/wallet/deposit/', {
            'amount': '50.00',
            'description': 'Test deposit',
        })
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.wallet.refresh_from_db()
        self.assertEqual(self.wallet.balance, Decimal('50.00'))

    def test_debit_decreases_balance(self):
        # Setup: deposit first
        self.wallet.balance = Decimal('100.00')
        self.wallet.save()

        response = self.client.post('/api/wallet/debit/', {
            'amount': '30.00',
            'transaction_type': 'withdrawal',
        })
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.wallet.refresh_from_db()
        self.assertEqual(self.wallet.balance, Decimal('70.00'))

    def test_debit_insufficient_funds_rejected(self):
        response = self.client.post('/api/wallet/debit/', {
            'amount': '50.00',
            'transaction_type': 'withdrawal',
        })
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('Insufficient funds', response.data['error'])

    def test_idempotency_prevents_double_deposit(self):
        """
        Two deposits with the same idempotency_key should result
        in only ONE transaction and ONE balance change.
        """
        key = 'unique-deposit-key-123'
        payload = {
            'amount': '100.00',
            'idempotency_key': key,
        }

        # First request — creates the transaction
        response1 = self.client.post('/api/wallet/deposit/', payload)
        self.assertEqual(response1.status_code, status.HTTP_201_CREATED)

        # Second request — returns the same transaction, no new deposit
        response2 = self.client.post('/api/wallet/deposit/', payload)
        self.assertEqual(response2.status_code, status.HTTP_200_OK)

        # Balance should be 100, not 200
        self.wallet.refresh_from_db()
        self.assertEqual(self.wallet.balance, Decimal('100.00'))

        # Only one transaction should exist
        self.assertEqual(
            Transaction.objects.filter(idempotency_key=key).count(), 1
        )

    def test_frozen_wallet_blocks_transactions(self):
        self.wallet.balance = Decimal('100.00')
        self.wallet.is_frozen = True
        self.wallet.save()

        response = self.client.post('/api/wallet/debit/', {
            'amount': '10.00',
            'transaction_type': 'withdrawal',
        })
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_transaction_records_balance_before_and_after(self):
        self.wallet.balance = Decimal('100.00')
        self.wallet.save()

        self.client.post('/api/wallet/debit/', {
            'amount': '30.00',
            'transaction_type': 'entry_fee',
        })

        txn = Transaction.objects.latest('created_at')
        self.assertEqual(txn.balance_before, Decimal('100.00'))
        self.assertEqual(txn.balance_after, Decimal('70.00'))
        self.assertEqual(txn.transaction_type, 'entry_fee')
