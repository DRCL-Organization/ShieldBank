from django.db import models
from django.db.models import Q
from django.utils import timezone

from banking.models import BankAccount


class Card(models.Model):
    VISA = 'visa'
    MASTERCARD = 'mastercard'
    NETWORK_CHOICES = [(VISA, 'Visa'), (MASTERCARD, 'Mastercard')]

    ACTIVE = 'active'
    FROZEN = 'frozen'
    STATUS_CHOICES = [(ACTIVE, 'Activ'), (FROZEN, 'Blocat temporar')]

    account = models.OneToOneField(BankAccount, on_delete=models.PROTECT, related_name='card')
    network = models.CharField(max_length=10, choices=NETWORK_CHOICES)
    pan_encrypted = models.TextField()
    pan_last4 = models.CharField(max_length=4)
    expiry_month = models.PositiveSmallIntegerField()
    expiry_year = models.PositiveSmallIntegerField()
    holder_name = models.CharField(max_length=26)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=ACTIVE)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(expiry_month__gte=1, expiry_month__lte=12), name='expiry_month_valid'
            ),
        ]

    def __str__(self):
        return f'{self.get_network_display()} •• {self.pan_last4}'

    def is_expired(self, today):
        return (self.expiry_year, self.expiry_month) < (today.year, today.month)
