from decimal import Decimal

from rest_framework import serializers

from accounts.models import User

from .models import BankAccount, Beneficiary, Transaction

RECENT_TRANSACTIONS = 10


class TransactionSerializer(serializers.ModelSerializer):
    direction = serializers.SerializerMethodField()
    counterparty_iban = serializers.SerializerMethodField()

    class Meta:
        model = Transaction
        fields = [
            'id',
            'kind',
            'direction',
            'amount',
            'counterparty_iban',
            'description',
            'created_at',
        ]

    def get_direction(self, transaction) -> str:
        if transaction.from_account_id == self.context['account'].id:
            return 'out'
        return 'in'

    def get_counterparty_iban(self, transaction) -> str | None:
        if transaction.kind != Transaction.TRANSFER:
            return None
        if self.get_direction(transaction) == 'out':
            return transaction.to_account.iban
        return transaction.from_account.iban


class BankAccountSerializer(serializers.ModelSerializer):
    recent_transactions = serializers.SerializerMethodField()

    class Meta:
        model = BankAccount
        fields = [
            'id',
            'iban',
            'kind',
            'currency',
            'balance',
            'credit_limit',
            'recent_transactions',
        ]

    def get_recent_transactions(self, account) -> list[dict]:
        transactions = account.transactions()[:RECENT_TRANSACTIONS]
        return TransactionSerializer(transactions, many=True, context={'account': account}).data


class UserSerializer(serializers.ModelSerializer):
    accounts = BankAccountSerializer(many=True, read_only=True)

    class Meta:
        model = User
        fields = ['id', 'first_name', 'last_name', 'email', 'is_staff', 'accounts']


class TransferSerializer(serializers.Serializer):
    from_account = serializers.IntegerField()
    to_iban = serializers.CharField(max_length=34)
    amount = serializers.DecimalField(
        max_digits=14,
        decimal_places=2,
        min_value=Decimal('0.01'),
        error_messages={'min_value': 'Suma trebuie să fie mai mare decât 0.'},
    )
    description = serializers.CharField(
        max_length=255, required=False, allow_blank=True, default=''
    )

    def validate_to_iban(self, value):
        return value.replace(' ', '').upper()


class SentTransferSerializer(serializers.ModelSerializer):
    to_iban = serializers.CharField(source='to_account.iban')
    currency = serializers.CharField(source='from_account.currency')

    class Meta:
        model = Transaction
        fields = [
            'id',
            'from_account',
            'to_iban',
            'amount',
            'currency',
            'description',
            'created_at',
        ]


class BeneficiarySerializer(serializers.ModelSerializer):
    class Meta:
        model = Beneficiary
        fields = ['id', 'name', 'iban', 'created_at']
        read_only_fields = ['id', 'created_at']

    def validate_iban(self, value):
        iban = value.replace(' ', '').upper()
        account = BankAccount.objects.filter(iban=iban).first()
        if account is None:
            raise serializers.ValidationError('Nu există niciun cont ShieldBank cu IBAN-ul ăsta.')
        if account.owner_id == self.context['request'].user.pk:
            raise serializers.ValidationError(
                'E contul tău. Îl găsești la Transfer, sub câmpul IBAN.'
            )
        return iban


class BeneficiaryNameSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=70)
