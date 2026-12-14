from django.urls import path

from .views import (
    AccountTransactionsView,
    BeneficiaryDetailView,
    BeneficiaryListView,
    BeneficiaryPaymentsView,
    MeView,
    RecentTransfersView,
    TransferView,
)

urlpatterns = [
    path('me/', MeView.as_view(), name='me'),
    path(
        'accounts/<int:account_id>/transactions/',
        AccountTransactionsView.as_view(),
        name='account-transactions',
    ),
    path('transfers/', TransferView.as_view(), name='transfers'),
    path('transfers/recent/', RecentTransfersView.as_view(), name='recent-transfers'),
    path('beneficiaries/', BeneficiaryListView.as_view(), name='beneficiaries'),
    path(
        'beneficiaries/<int:beneficiary_id>/',
        BeneficiaryDetailView.as_view(),
        name='beneficiary',
    ),
    path(
        'beneficiaries/<int:beneficiary_id>/payments/',
        BeneficiaryPaymentsView.as_view(),
        name='beneficiary-payments',
    ),
]
