from rest_framework.decorators import api_view
from rest_framework.response import Response


@api_view(["GET", "HEAD"])
def health(request):
    """Report that the API is running."""
    return Response({"status": "broken"})
