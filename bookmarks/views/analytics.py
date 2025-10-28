from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.http import JsonResponse

from bookmarks.services import analytics
from bookmarks.type_defs import HttpRequest


@login_required
def analytics_view(request: HttpRequest):
    """Display the analytics dashboard."""
    days = int(request.GET.get("days", 30))

    # Validate days parameter
    if days < 1 or days > 365:
        days = 30

    try:
        analytics_data = analytics.get_bookmark_analytics(request.user, days)
    except Exception:
        analytics_data = {}

    return render(
        request,
        "bookmarks/analytics.html",
        {
            "page_title": "Analytics - Linkding",
            "analytics_data": analytics_data,
            "selected_days": days,
        },
    )


@login_required
def analytics_api(request: HttpRequest):
    """API endpoint for analytics data (for AJAX requests)."""
    days = int(request.GET.get("days", 30))

    # Validate days parameter
    if days < 1 or days > 365:
        return JsonResponse(
            {"error": "Days parameter must be between 1 and 365."},
            status=400,
        )

    try:
        analytics_data = analytics.get_bookmark_analytics(request.user, days)
        return JsonResponse(analytics_data)
    except Exception as e:
        return JsonResponse(
            {"error": "Failed to generate analytics data."},
            status=500,
        )
