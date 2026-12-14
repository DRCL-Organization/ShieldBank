import threading

from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction
from django.db.models import Q

from .exceptions import (
    AccountNotFound,
    CreditAccountError,
    CurrencyMismatch,
    InsufficientFunds,
    SameAccount,
)
from .models import BankAccount, Transaction


def transfer(*, user, from_account_id, to_iban, amount, description=''):
    with transaction.atomic():
        accounts = (
            BankAccount.objects.select_for_update()
            .filter(Q(pk=from_account_id, owner=user) | Q(iban=to_iban))
            .order_by('pk')
        )
        source = None
        destination = None
        for account in accounts:
            if account.pk == from_account_id and account.owner_id == user.pk:
                source = account
            if account.iban == to_iban:
                destination = account

        if source is None or destination is None:
            raise AccountNotFound('Contul nu există.')
        if source.pk == destination.pk:
            raise SameAccount('Nu poți trimite bani în același cont. Alege alt IBAN.')
        if source.currency != destination.currency:
            raise CurrencyMismatch(
                f'Contul destinație e în {destination.currency}, iar al tău în {source.currency}. '
                'Poți trimite doar între conturi în aceeași monedă.'
            )
        if source.kind == BankAccount.CREDIT:
            raise CreditAccountError('Din contul cardului de credit plătești doar cu cardul.')
        if destination.kind == BankAccount.CREDIT:
            if destination.owner_id != user.pk:
                raise CreditAccountError(
                    'Datoria unui card de credit o poate plăti doar titularul lui.'
                )
            check_credit_limit(destination, amount)

        if source.balance < amount:
            raise InsufficientFunds(
                f'Fonduri insuficiente. Sold disponibil: {source.balance} {source.currency}.'
            )

        source.balance -= amount
        destination.balance += amount
        source.save(update_fields=['balance'])
        destination.save(update_fields=['balance'])

        created = Transaction.objects.create(
            from_account=source,
            to_account=destination,
            amount=amount,
            kind=Transaction.TRANSFER,
            description=description,
        )

        if amount > settings.LARGE_TRANSFER_THRESHOLD:
            subject, body = large_transfer_email(user, source, destination, amount)
            transaction.on_commit(lambda: send_in_background(subject, body, user.email))

        return created


def large_transfer_email(user, source, destination, amount):
    subject = f'Transfer de {amount} {source.currency} din contul tău'
    body = (
        f'Bună, {user.first_name},\n\n'
        f'Din contul {source.iban} au plecat {amount} {source.currency} '
        f'către {destination.iban}.\n\n'
        'Dacă nu ai făcut tu acest transfer, contactează banca imediat.'
    )
    return subject, body


def send_in_background(subject, body, recipient):
    threading.Thread(
        target=send_mail,
        args=(subject, body, None, [recipient]),
        name='large-transfer-alert',
    ).start()


def check_credit_limit(account, amount):
    debt = account.credit_limit - account.balance
    if amount > debt:
        raise CreditAccountError(
            f'Poți plăti cel mult datoria cardului: {debt} {account.currency}.'
        )


def credit_account(*, account_id, amount, kind, description=''):
    with transaction.atomic():
        account = BankAccount.objects.select_for_update().filter(pk=account_id).first()
        if account is None:
            raise AccountNotFound('Contul nu există.')
        if account.kind == BankAccount.CREDIT:
            check_credit_limit(account, amount)

        account.balance += amount
        account.save(update_fields=['balance'])

        return Transaction.objects.create(
            to_account=account, amount=amount, kind=kind, description=description
        )


def debit_account(*, account_id, amount, kind, description=''):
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
            from_account=account, amount=amount, kind=kind, description=description
        )


def withdraw(*, account_id, amount):
    return debit_account(account_id=account_id, amount=amount, kind=Transaction.WITHDRAWAL)
