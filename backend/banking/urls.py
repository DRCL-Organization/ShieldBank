from django.urls import path

from .views import AccountTransactionsView, MeView, TransferView

urlpatterns = [
    path('me/', MeView.as_view(), name='me'),
    path(
        'accounts/<int:account_id>/transactions/',
        AccountTransactionsView.as_view(),
        name='account-transactions',
    ),
    path('transfers/', TransferView.as_view(), name='transfers'),
]
