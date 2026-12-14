from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework.generics import ListAPIView
from rest_framework.permissions import IsAdminUser

from .models import AuditLog
from .serializers import AuditLogSerializer, AuditQuerySerializer


@extend_schema_view(get=extend_schema(parameters=[AuditQuerySerializer]))
class AuditLogView(ListAPIView):
    serializer_class = AuditLogSerializer
    permission_classes = [IsAdminUser]
    pagination_class = None

    def get_queryset(self):
        query = AuditQuerySerializer(data=self.request.query_params)
        query.is_valid(raise_exception=True)

        entries = AuditLog.objects.select_related('user').exclude(method='OPTIONS')
        if query.validated_data['blocked']:
            entries = entries.filter(status_code=429)
        return entries[: query.validated_data['limit']]
