from django.urls import path

from recap.views import health, recap

urlpatterns = [
    path("api/health/", health, name="health"),
    path("api/recap/", recap, name="recap"),
]
