from django.urls import path
from . import views

urlpatterns = [
    path('wallet/', views.WalletDetailView.as_view(), name='wallet-detail'),
    path('wallet/deposit/', views.DepositView.as_view(), name='wallet-deposit'),
    path('wallet/debit/', views.DebitView.as_view(), name='wallet-debit'),
    path('wallet/transactions/', views.TransactionHistoryView.as_view(), name='wallet-transactions'),
]
