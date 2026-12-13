from django.db.models import Prefetch
from django.shortcuts import get_object_or_404
from rest_framework.generics import ListAPIView, RetrieveAPIView

from accounts.models import User

from .models import BankAccount
from .serializers import TransactionSerializer, UserSerializer


class MeView(RetrieveAPIView):
    serializer_class = UserSerializer

    def get_object(self):
        accounts = Prefetch('accounts', queryset=BankAccount.objects.order_by('id'))
        return User.objects.prefetch_related(accounts).get(pk=self.request.user.pk)


class AccountTransactionsView(ListAPIView):
    serializer_class = TransactionSerializer

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        self.account = get_object_or_404(
            BankAccount, pk=self.kwargs['account_id'], owner=request.user
        )

    def get_queryset(self):
        return self.account.transactions()

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['account'] = self.account
        return context
