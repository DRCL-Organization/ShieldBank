from rest_framework import serializers

from .models import AuditLog

MAX_AUDIT_ENTRIES = 200


class AuditLogSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(source='user.email', default=None, read_only=True)
    blocked = serializers.SerializerMethodField()

    class Meta:
        model = AuditLog
        fields = [
            'id',
            'created_at',
            'ip',
            'email',
            'method',
            'path',
            'status_code',
            'latency_ms',
            'blocked',
        ]

    def get_blocked(self, entry) -> bool:
        return entry.status_code == 429


class AuditQuerySerializer(serializers.Serializer):
    limit = serializers.IntegerField(min_value=1, max_value=MAX_AUDIT_ENTRIES, default=50)
    blocked = serializers.BooleanField(default=False)
