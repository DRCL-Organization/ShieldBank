from django.urls import path

from .views import CardListView, CardPaymentView, CardRevealView, CardStatusView

urlpatterns = [
    path('cards/', CardListView.as_view(), name='cards'),
    path('cards/<int:card_id>/', CardStatusView.as_view(), name='card-status'),
    path('cards/<int:card_id>/reveal/', CardRevealView.as_view(), name='card-reveal'),
    path('cards/<int:card_id>/payments/', CardPaymentView.as_view(), name='card-payments'),
]
