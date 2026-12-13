from django.db import transaction

from .exceptions import AccountNotFound, CurrencyMismatch, InsufficientFunds, SameAccount
from .models import BankAccount, Transaction


def transfer(*, user, from_account_id, to_iban, amount, description=''):
    with transaction.atomic():
        source = BankAccount.objects.filter(pk=from_account_id, owner=user).first()
        destination = BankAccount.objects.filter(iban=to_iban).first()
        if source is None or destination is None:
            raise AccountNotFound('Contul nu există.')
        if source.pk == destination.pk:
            raise SameAccount('Nu poți trimite bani în același cont. Alege alt IBAN.')
        if source.currency != destination.currency:
            raise CurrencyMismatch(
                f'Contul destinație e în {destination.currency}, iar al tău în {source.currency}. '
                'Poți trimite doar între conturi în aceeași monedă.'
            )

        locked = {}
        for account_id in sorted([source.pk, destination.pk]):
            locked[account_id] = BankAccount.objects.select_for_update().get(pk=account_id)
        source = locked[source.pk]
        destination = locked[destination.pk]

        if source.balance < amount:
            raise InsufficientFunds(
                f'Fonduri insuficiente. Sold disponibil: {source.balance} {source.currency}.'
            )

        source.balance -= amount
        destination.balance += amount
        source.save(update_fields=['balance'])
        destination.save(update_fields=['balance'])

        return Transaction.objects.create(
            from_account=source,
            to_account=destination,
            amount=amount,
            kind=Transaction.TRANSFER,
            description=description,
        )


def withdraw(*, account_id, amount):
    with transaction.atomic():
        account = BankAccount.objects.select_for_update().filter(pk=account_id).first()
        if account is None:
            raise AccountNotFound('Contul nu există.')

        if account.balance < amount:
            raise InsufficientFunds(
                f'Fonduri insuficiente. Sold disponibil: {account.balance} {account.currency}.'
            )

        account.balance -= amount
        account.save(update_fields=['balance'])

        return Transaction.objects.create(
            from_account=account, amount=amount, kind=Transaction.WITHDRAWAL
        )
