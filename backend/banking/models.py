from decimal import Decimal

from django.conf import settings
from django.db import models
from django.db.models import F, Q
from django.utils import timezone


class BankAccount(models.Model):
    CURRENT = 'current'
    SAVINGS = 'savings'
    INVESTMENT = 'investment'
    CREDIT = 'credit'
    KIND_CHOICES = [
        (CURRENT, 'Cont curent'),
        (SAVINGS, 'Cont de economii'),
        (INVESTMENT, 'Cont de investitii'),
        (CREDIT, 'Cont de credit'),
    ]

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='accounts'
    )
    iban = models.CharField(max_length=34, unique=True)
    kind = models.CharField(max_length=20, choices=KIND_CHOICES, default=CURRENT)
    currency = models.CharField(max_length=3, default='RON')
    balance = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    credit_limit = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=Q(balance__gte=0), name='balance_not_negative'),
            models.CheckConstraint(
                condition=Q(credit_limit__gte=0), name='credit_limit_not_negative'
            ),
            models.CheckConstraint(
                condition=~Q(kind='credit') | Q(balance__lte=F('credit_limit')),
                name='credit_balance_within_limit',
            ),
        ]

    def __str__(self):
        return f'{self.iban} ({self.owner})'

    def transactions(self):
        return Transaction.objects.filter(Q(from_account=self) | Q(to_account=self)).select_related(
            'from_account', 'to_account'
        )


class Transaction(models.Model):
    TRANSFER = 'transfer'
    DEPOSIT = 'deposit'
    WITHDRAWAL = 'withdrawal'
    CARD_PAYMENT = 'card_payment'
    LOAN_DISBURSEMENT = 'loan_disbursement'
    LOAN_PAYMENT = 'loan_payment'
    KIND_CHOICES = [
        (TRANSFER, 'Transfer'),
        (DEPOSIT, 'Depunere'),
        (WITHDRAWAL, 'Retragere'),
        (CARD_PAYMENT, 'Plata cu cardul'),
        (LOAN_DISBURSEMENT, 'Credit primit'),
        (LOAN_PAYMENT, 'Rata credit'),
    ]

    # PROTECT: un cont cu tranzactii nu poate fi sters, istoricul ramane
    from_account = models.ForeignKey(
        BankAccount,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='sent_transactions',
    )
    to_account = models.ForeignKey(
        BankAccount,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='received_transactions',
    )
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    kind = models.CharField(max_length=20, choices=KIND_CHOICES)
    description = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ['-created_at']
        constraints = [
            models.CheckConstraint(condition=Q(amount__gt=0), name='amount_positive'),
            models.CheckConstraint(
                condition=(
                    Q(kind='transfer', from_account__isnull=False, to_account__isnull=False)
                    | Q(
                        kind__in=['deposit', 'loan_disbursement'],
                        from_account__isnull=True,
                        to_account__isnull=False,
                    )
                    | Q(
                        kind__in=['withdrawal', 'card_payment', 'loan_payment'],
                        from_account__isnull=False,
                        to_account__isnull=True,
                    )
                ),
                name='accounts_match_kind',
            ),
        ]

    def __str__(self):
        return f'{self.get_kind_display()} {self.amount} RON'


class Beneficiary(models.Model):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='beneficiaries'
    )
    name = models.CharField(max_length=70)
    iban = models.CharField(max_length=34)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ['name']
        constraints = [
            models.UniqueConstraint(fields=['owner', 'iban'], name='beneficiary_unique_per_owner'),
        ]

    def __str__(self):
        return f'{self.name} ({self.iban})'
