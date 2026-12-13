from django.urls import path

from .views import RiskVaRView

urlpatterns = [
    path('risk/var/', RiskVaRView.as_view(), name='risk-var'),
]
