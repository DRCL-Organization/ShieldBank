from django.conf import settings
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

urlpatterns = [
    path(settings.ADMIN_URL, admin.site.urls),
    path('api/', include('accounts.urls')),
    path('api/', include('banking.urls')),
    path('api/', include('risk.urls')),
    path('api/', include('scoring.urls')),
    path('api/', include('audit.urls')),
    path('api/', include('cards.urls')),
    path('api/', include('loans.urls')),
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger'),
]
