from django.db import IntegrityError, transaction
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
from .models import BankAccount, Beneficiary, Transaction
from .serializers import (
    BeneficiaryNameSerializer,
    BeneficiarySerializer,
    SentTransferSerializer,
    TransactionSerializer,
    TransferSerializer,
    UserSerializer,
)

MAX_BENEFICIARIES = 50
RECENT_PAYMENTS = 10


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


def sent_transfers(user):
    return (
        Transaction.objects.filter(kind=Transaction.TRANSFER, from_account__owner=user)
        .select_related('from_account', 'to_account')
        .order_by('-created_at')
    )


class RecentTransfersView(GenericAPIView):
    serializer_class = SentTransferSerializer

    def get(self, request):
        transfers = sent_transfers(request.user)[:RECENT_PAYMENTS]
        return Response(SentTransferSerializer(transfers, many=True).data)


class BeneficiaryListView(GenericAPIView):
    serializer_class = BeneficiarySerializer

    def get(self, request):
        beneficiaries = Beneficiary.objects.filter(owner=request.user)[:MAX_BENEFICIARIES]
        return Response(BeneficiarySerializer(beneficiaries, many=True).data)

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        if Beneficiary.objects.filter(owner=request.user).count() >= MAX_BENEFICIARIES:
            message = f'Ai deja {MAX_BENEFICIARIES} de beneficiari. Șterge unul ca să adaugi altul.'
            return Response({'detail': message}, status=status.HTTP_400_BAD_REQUEST)
        try:
            with transaction.atomic():
                beneficiary = serializer.save(owner=request.user)
        except IntegrityError:
            return Response(
                {'iban': ['Ai salvat deja beneficiarul ăsta.']},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(BeneficiarySerializer(beneficiary).data, status=status.HTTP_201_CREATED)


class BeneficiaryDetailView(GenericAPIView):
    serializer_class = BeneficiaryNameSerializer

    @extend_schema(responses={200: BeneficiarySerializer})
    def patch(self, request, beneficiary_id):
        beneficiary = get_object_or_404(Beneficiary, pk=beneficiary_id, owner=request.user)
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        beneficiary.name = serializer.validated_data['name']
        beneficiary.save(update_fields=['name'])
        return Response(BeneficiarySerializer(beneficiary).data)

    @extend_schema(responses={204: None})
    def delete(self, request, beneficiary_id):
        beneficiary = get_object_or_404(Beneficiary, pk=beneficiary_id, owner=request.user)
        beneficiary.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class BeneficiaryPaymentsView(GenericAPIView):
    serializer_class = SentTransferSerializer

    def get(self, request, beneficiary_id):
        beneficiary = get_object_or_404(Beneficiary, pk=beneficiary_id, owner=request.user)
        payments = sent_transfers(request.user).filter(to_account__iban=beneficiary.iban)
        return Response(SentTransferSerializer(payments[:RECENT_PAYMENTS], many=True).data)
