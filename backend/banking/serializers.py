from decimal import Decimal

from rest_framework import serializers

from accounts.models import User

from .models import BankAccount, Transaction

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
