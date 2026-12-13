from django.urls import path

from .views import AccountTransactionsView, MeView

urlpatterns = [
    path('me/', MeView.as_view(), name='me'),
    path(
        'accounts/<int:account_id>/transactions/',
        AccountTransactionsView.as_view(),
        name='account-transactions',
    ),
]
