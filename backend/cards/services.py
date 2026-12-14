import unicodedata

from django.db import IntegrityError, transaction
from django.utils import timezone

from banking.models import Transaction
from banking.services import debit_account

from .crypto import encrypt_card_number
from .exceptions import CardError, CardNotFound
from .models import Card
from .numbers import generate_card_number

CARD_VALID_YEARS = 4
HOLDER_NAME_LENGTH = 26


def holder_name(user):
    full_name = f'{user.first_name} {user.last_name}'
    without_diacritics = unicodedata.normalize('NFKD', full_name).encode('ascii', 'ignore')
    return without_diacritics.decode().upper()[:HOLDER_NAME_LENGTH]


def issue_card(account, network):
    number = generate_card_number(network)
    today = timezone.localdate()
    try:
        with transaction.atomic():
            return Card.objects.create(
                account=account,
                network=network,
                pan_encrypted=encrypt_card_number(number),
                pan_last4=number[-4:],
                expiry_month=today.month,
                expiry_year=today.year + CARD_VALID_YEARS,
                holder_name=holder_name(account.owner),
            )
    except IntegrityError as error:
        raise CardError('Contul ăsta are deja un card.') from error


def pay_with_card(*, user, card_id, merchant, amount):
    with transaction.atomic():
        card = Card.objects.select_for_update().filter(pk=card_id, account__owner=user).first()
        if card is None:
            raise CardNotFound('Cardul nu există.')
        if card.status == Card.FROZEN:
            raise CardError('Cardul e blocat temporar. Deblochează-l și încearcă din nou.')
        if card.is_expired(timezone.localdate()):
            raise CardError('Cardul a expirat.')

        return debit_account(
            account_id=card.account_id,
            amount=amount,
            kind=Transaction.CARD_PAYMENT,
            description=f'Card •• {card.pan_last4} · {merchant}',
        )
