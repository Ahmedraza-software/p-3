from django.contrib import admin
from django.urls import path, include
from accounts.urls import api_urlpatterns

urlpatterns = [
    path("admin/", admin.site.urls),

    # UI routes
    path("", include("accounts.urls")),

    # API routes with prefix
    path("api/", include((api_urlpatterns, "accounts"), namespace="api")),
]
