import secrets

CARD_NUMBER_LENGTH = 16
NETWORK_PREFIXES = {
    'visa': ['4'],
    'mastercard': ['51', '52', '53', '54', '55'],
}


def luhn_check_digit(digits):
    total = 0
    for position, digit in enumerate(reversed(digits)):
        value = int(digit)
        if position % 2 == 0:
            value *= 2
            if value > 9:
                value -= 9
        total += value
    return str((10 - total % 10) % 10)


def is_luhn_valid(number):
    return luhn_check_digit(number[:-1]) == number[-1]


def generate_card_number(network):
    prefix = secrets.choice(NETWORK_PREFIXES[network])
    random_length = CARD_NUMBER_LENGTH - len(prefix) - 1
    body = prefix + ''.join(str(secrets.randbelow(10)) for _ in range(random_length))
    return body + luhn_check_digit(body)
