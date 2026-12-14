from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.exceptions import NotFound
from rest_framework.generics import GenericAPIView
from rest_framework.response import Response

from banking.exceptions import InsufficientFunds
from banking.models import BankAccount
from banking.serializers import TransactionSerializer

from .crypto import card_cvv, decrypt_card_number
from .exceptions import CardError, CardNotFound
from .models import Card
from .serializers import (
    CardDetailsSerializer,
    CardIssueSerializer,
    CardPaymentSerializer,
    CardRevealSerializer,
    CardSerializer,
    CardStatusSerializer,
)
from .services import issue_card, pay_with_card


def owned_card(request, card_id):
    cards = Card.objects.select_related('account')
    return get_object_or_404(cards, pk=card_id, account__owner=request.user)


class CardListView(GenericAPIView):
    serializer_class = CardSerializer

    def get(self, request):
        cards = (
            Card.objects.filter(account__owner=request.user)
            .select_related('account')
            .order_by('account_id')
        )
        return Response(CardSerializer(cards, many=True).data)

    @extend_schema(request=CardIssueSerializer, responses={201: CardSerializer})
    def post(self, request):
        serializer = CardIssueSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        account = get_object_or_404(
            BankAccount, pk=serializer.validated_data['account'], owner=request.user
        )
        if account.kind == BankAccount.CREDIT:
            return Response(
                {'detail': 'Cardul de credit se cere din pagina Credit.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            card = issue_card(account, serializer.validated_data['network'])
        except CardError as error:
            return Response({'detail': str(error)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(CardSerializer(card).data, status=status.HTTP_201_CREATED)


class CardStatusView(GenericAPIView):
    serializer_class = CardStatusSerializer

    @extend_schema(responses={200: CardSerializer})
    def patch(self, request, card_id):
        card = owned_card(request, card_id)
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        card.status = serializer.validated_data['status']
        card.save(update_fields=['status'])
        return Response(CardSerializer(card).data)


class CardRevealView(GenericAPIView):
    serializer_class = CardRevealSerializer

    @extend_schema(responses={200: CardDetailsSerializer})
    def post(self, request, card_id):
        card = owned_card(request, card_id)
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        if not request.user.check_password(serializer.validated_data['password']):
            return Response(
                {'password': ['Parola nu e corectă.']}, status=status.HTTP_403_FORBIDDEN
            )

        number = decrypt_card_number(card.pan_encrypted)
        details = {
            'number': number,
            'cvv': card_cvv(number, card.expiry_month, card.expiry_year),
            'expiry_month': card.expiry_month,
            'expiry_year': card.expiry_year,
            'holder_name': card.holder_name,
        }
        return Response(details, headers={'Cache-Control': 'no-store'})


class CardPaymentView(GenericAPIView):
    serializer_class = CardPaymentSerializer

    @extend_schema(responses={201: TransactionSerializer})
    def post(self, request, card_id):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            created = pay_with_card(
                user=request.user,
                card_id=card_id,
                merchant=serializer.validated_data['merchant'],
                amount=serializer.validated_data['amount'],
            )
        except CardNotFound as error:
            raise NotFound(str(error)) from error
        except (CardError, InsufficientFunds) as error:
            return Response({'detail': str(error)}, status=status.HTTP_400_BAD_REQUEST)

        body = TransactionSerializer(created, context={'account': created.from_account}).data
        return Response(body, status=status.HTTP_201_CREATED)
