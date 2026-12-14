import base64
import hashlib
import hmac

from cryptography.fernet import Fernet
from django.conf import settings


def derived_key(purpose):
    return hashlib.sha256(f'{purpose}:{settings.CARD_KEY}'.encode()).digest()


def number_cipher():
    return Fernet(base64.urlsafe_b64encode(derived_key('number')))


def encrypt_card_number(number):
    return number_cipher().encrypt(number.encode()).decode()


def decrypt_card_number(token):
    return number_cipher().decrypt(token.encode()).decode()


def card_cvv(number, expiry_month, expiry_year):
    message = f'{number}{expiry_month:02d}{expiry_year}'.encode()
    digest = hmac.new(derived_key('cvv'), message, hashlib.sha256).digest()
    return f'{int.from_bytes(digest[:4], "big") % 1000:03d}'
