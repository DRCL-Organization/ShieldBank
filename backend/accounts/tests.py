import pytest
from django.db import IntegrityError

from .models import User


@pytest.mark.django_db
def test_doi_clienti_nu_pot_avea_acelasi_email():
    User.objects.create_user('ana@example.com', 'Ana', 'Popescu', 'parola123')

    with pytest.raises(IntegrityError):
        User.objects.create_user('ana@example.com', 'Ana', 'Ionescu', 'parola456')


@pytest.mark.django_db
def test_parola_nu_se_salveaza_in_clar():
    user = User.objects.create_user('ana@example.com', 'Ana', 'Popescu', 'parola123')

    assert user.password != 'parola123'
    assert user.check_password('parola123')
