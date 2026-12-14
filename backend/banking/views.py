from django.db.models import Prefetch
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.exceptions import NotFound
from rest_framework.generics import GenericAPIView, ListAPIView, RetrieveAPIView
from rest_framework.response import Response

from accounts.models import User

from . import services
from .exceptions import (
    AccountNotFound,
    CreditAccountError,
    CurrencyMismatch,
    InsufficientFunds,
    SameAccount,
)
from .models import BankAccount
from .serializers import TransactionSerializer, TransferSerializer, UserSerializer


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


class TransferView(GenericAPIView):
    serializer_class = TransferSerializer

    @extend_schema(responses={201: TransactionSerializer})
    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            created = services.transfer(
                user=request.user,
                from_account_id=serializer.validated_data['from_account'],
                to_iban=serializer.validated_data['to_iban'],
                amount=serializer.validated_data['amount'],
                description=serializer.validated_data['description'],
            )
        except AccountNotFound as error:
            raise NotFound(str(error)) from error
        except (InsufficientFunds, SameAccount, CurrencyMismatch, CreditAccountError) as error:
            return Response({'detail': str(error)}, status=status.HTTP_400_BAD_REQUEST)

        body = TransactionSerializer(created, context={'account': created.from_account}).data
        return Response(body, status=status.HTTP_201_CREATED)
