from django.conf import settings
from rest_framework.decorators import api_view
from rest_framework.response import Response

from recap.cards import build_cards
from recap.season import SeasonNotReady, load_latest_season


@api_view(["GET", "HEAD"])
def health(request):
    """Report that the API is running."""
    return Response({"status": "ok"})


@api_view(["GET"])
def recap(request):
    """Send the finished cards, so the frontend only has to show them."""
    try:
        season = load_latest_season(settings.DATA_FOLDER)
    except SeasonNotReady as error:
        return Response({"detail": str(error)}, status=404)
    return Response({"season": season.year, "cards": build_cards(season)})
