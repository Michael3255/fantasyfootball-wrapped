from django.urls import path

from recap.views import health

urlpatterns = [
    path("api/health/", health, name="health"),
]
