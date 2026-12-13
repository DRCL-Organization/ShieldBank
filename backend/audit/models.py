from django.conf import settings
from django.db import models
from django.utils import timezone


class AuditLog(models.Model):
    created_at = models.DateTimeField(default=timezone.now, db_index=True)
    ip = models.GenericIPAddressField()
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='+',
    )
    method = models.CharField(max_length=10)
    path = models.CharField(max_length=255)
    status_code = models.PositiveSmallIntegerField()
    latency_ms = models.FloatField()

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.method} {self.path} {self.status_code} ({self.ip})'
