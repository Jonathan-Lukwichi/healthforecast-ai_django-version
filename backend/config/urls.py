"""
URL configuration for HealthForecast AI project.
"""

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.http import JsonResponse


def api_root(request):
    """API root endpoint with welcome message."""
    return JsonResponse({
        "message": "Welcome to HealthForecast AI API",
        "version": "1.0.0",
        "endpoints": {
            "admin": "/admin/",
            "auth": "/api/auth/",
            "data": "/api/data/",
            "models": "/api/models/",
            "forecast": "/api/forecast/",
            "analytics": "/api/analytics/",
            "dashboard": "/api/dashboard/",
        }
    })


urlpatterns = [
    path('', api_root, name='api-root'),
    path('admin/', admin.site.urls),

    # API endpoints
    path('api/auth/', include('accounts.urls')),
    path('api/data/', include('data.urls')),
    path('api/models/', include('models.urls')),
    path('api/forecast/', include('forecast.urls')),
    path('api/analytics/', include('analytics.urls')),
    path('api/dashboard/', include('analytics.dashboard_urls')),
]

# Serve media files in development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
