from decimal import Decimal

from rest_framework import serializers

from .models import Card


class CardSerializer(serializers.ModelSerializer):
    last4 = serializers.CharField(source='pan_last4', read_only=True)
    account_kind = serializers.CharField(source='account.kind', read_only=True)
    account_iban = serializers.CharField(source='account.iban', read_only=True)

    class Meta:
        model = Card
        fields = [
            'id',
            'account',
            'account_kind',
            'account_iban',
            'network',
            'last4',
            'holder_name',
            'expiry_month',
            'expiry_year',
            'status',
            'created_at',
        ]


class CardIssueSerializer(serializers.Serializer):
    account = serializers.IntegerField()
    network = serializers.ChoiceField(choices=Card.NETWORK_CHOICES)


class CardStatusSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=Card.STATUS_CHOICES)


class CardRevealSerializer(serializers.Serializer):
    password = serializers.CharField(max_length=128, trim_whitespace=False, write_only=True)


class CardDetailsSerializer(serializers.Serializer):
    number = serializers.CharField()
    cvv = serializers.CharField()
    expiry_month = serializers.IntegerField()
    expiry_year = serializers.IntegerField()
    holder_name = serializers.CharField()


class CardPaymentSerializer(serializers.Serializer):
    merchant = serializers.CharField(max_length=60)
    amount = serializers.DecimalField(
        max_digits=14,
        decimal_places=2,
        min_value=Decimal('0.01'),
        error_messages={'min_value': 'Suma trebuie să fie mai mare decât 0.'},
    )
