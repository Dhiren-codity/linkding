import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any
from collections import Counter, defaultdict

from django.contrib.auth.models import User
from django.db.models import Count, Q, Avg
from django.utils import timezone

from bookmarks.models import Bookmark, Tag

logger = logging.getLogger(__name__)


def get_bookmark_analytics(user: User, days: int = 30) -> Dict[str, Any]:
    """
    Generate comprehensive analytics for a user's bookmarks.

    Args:
        user: The user to generate analytics for
        days: Number of days to look back for time-based analytics

    Returns:
        Dictionary containing various analytics metrics
    """
    end_date = timezone.now()
    start_date = end_date - timedelta(days=days)

    # Get user's bookmarks
    user_bookmarks = Bookmark.objects.filter(owner=user)
    recent_bookmarks = user_bookmarks.filter(date_added__gte=start_date)

    analytics = {
        "overview": _get_overview_stats(user_bookmarks, recent_bookmarks),
        "time_analytics": _get_time_analytics(user_bookmarks, recent_bookmarks, days),
        "tag_analytics": _get_tag_analytics(user_bookmarks),
        "domain_analytics": _get_domain_analytics(user_bookmarks),
        "reading_habits": _get_reading_habits(user_bookmarks),
        "productivity_metrics": _get_productivity_metrics(
            user_bookmarks, recent_bookmarks
        ),
    }

    return analytics


def _get_overview_stats(all_bookmarks, recent_bookmarks) -> Dict[str, Any]:
    """Get basic overview statistics."""
    total_bookmarks = all_bookmarks.count()
    recent_count = recent_bookmarks.count()
    archived_count = all_bookmarks.filter(is_archived=True).count()
    unread_count = all_bookmarks.filter(unread=True).count()
    shared_count = all_bookmarks.filter(shared=True).count()

    return {
        "total_bookmarks": total_bookmarks,
        "recent_bookmarks": recent_count,
        "archived_bookmarks": archived_count,
        "unread_bookmarks": unread_count,
        "shared_bookmarks": shared_count,
        "active_bookmarks": total_bookmarks - archived_count,
    }


def _get_time_analytics(all_bookmarks, recent_bookmarks, days: int) -> Dict[str, Any]:
    """Get time-based analytics."""
    end_date = timezone.now()
    start_date = end_date - timedelta(days=days)

    # Bookmarks added per day
    daily_counts = defaultdict(int)
    for bookmark in recent_bookmarks:
        day = bookmark.date_added.date()
        daily_counts[day] += 1

    # Convert to list of dictionaries for easier frontend consumption
    daily_data = [
        {"date": str(date), "count": count}
        for date, count in sorted(daily_counts.items())
    ]

    # Most active day
    most_active_day = (
        max(daily_counts.items(), key=lambda x: x[1]) if daily_counts else None
    )

    # Average bookmarks per day
    avg_per_day = recent_bookmarks.count() / days if days > 0 else 0

    return {
        "daily_bookmarks": daily_data,
        "most_active_day": {
            "date": str(most_active_day[0]) if most_active_day else None,
            "count": most_active_day[1] if most_active_day else 0,
        },
        "average_per_day": round(avg_per_day, 2),
        "period_days": days,
    }


def _get_tag_analytics(all_bookmarks) -> Dict[str, Any]:
    """Get tag-related analytics."""
    # Get tag usage counts
    tag_counts = Counter()
    for bookmark in all_bookmarks:
        for tag in bookmark.tags.all():
            tag_counts[tag.name] += 1

    # Most used tags
    most_used_tags = [
        {"name": tag, "count": count} for tag, count in tag_counts.most_common(10)
    ]

    # Bookmarks without tags
    untagged_count = all_bookmarks.filter(tags=None).count()

    # Average tags per bookmark
    total_tags = sum(tag_counts.values())
    avg_tags_per_bookmark = (
        total_tags / all_bookmarks.count() if all_bookmarks.count() > 0 else 0
    )

    return {
        "most_used_tags": most_used_tags,
        "untagged_bookmarks": untagged_count,
        "total_unique_tags": len(tag_counts),
        "average_tags_per_bookmark": round(avg_tags_per_bookmark, 2),
        "tag_distribution": [
            {"name": tag, "count": count} for tag, count in tag_counts.items()
        ],
    }


def _get_domain_analytics(all_bookmarks) -> Dict[str, Any]:
    """Get domain-related analytics."""
    domain_counts = Counter()

    for bookmark in all_bookmarks:
        try:
            # Extract domain from URL
            from urllib.parse import urlparse

            parsed_url = urlparse(bookmark.url)
            domain = parsed_url.netloc.lower()
            if domain:
                domain_counts[domain] += 1
        except Exception:
            continue

    # Most bookmarked domains
    most_bookmarked_domains = [
        {"domain": domain, "count": count}
        for domain, count in domain_counts.most_common(10)
    ]

    return {
        "most_bookmarked_domains": most_bookmarked_domains,
        "total_unique_domains": len(domain_counts),
        "domain_distribution": [
            {"domain": domain, "count": count}
            for domain, count in domain_counts.items()
        ],
    }


def _get_reading_habits(all_bookmarks) -> Dict[str, Any]:
    """Get reading habit analytics."""
    # Bookmarks with notes
    bookmarks_with_notes = all_bookmarks.exclude(notes="").count()

    # Average note length
    bookmarks_with_notes_qs = all_bookmarks.exclude(notes="")
    avg_note_length = 0
    if bookmarks_with_notes_qs.exists():
        total_length = sum(len(b.notes) for b in bookmarks_with_notes_qs)
        avg_note_length = total_length / bookmarks_with_notes_qs.count()

    # Bookmarks with descriptions
    bookmarks_with_descriptions = all_bookmarks.exclude(description="").count()

    return {
        "bookmarks_with_notes": bookmarks_with_notes,
        "average_note_length": round(avg_note_length, 2),
        "bookmarks_with_descriptions": bookmarks_with_descriptions,
        "note_usage_percentage": round(
            (bookmarks_with_notes / all_bookmarks.count() * 100)
            if all_bookmarks.count() > 0
            else 0,
            2,
        ),
    }


def _get_productivity_metrics(all_bookmarks, recent_bookmarks) -> Dict[str, Any]:
    """Get productivity-related metrics."""
    # Archive rate (percentage of bookmarks that get archived)
    archived_count = all_bookmarks.filter(is_archived=True).count()
    archive_rate = (
        (archived_count / all_bookmarks.count() * 100)
        if all_bookmarks.count() > 0
        else 0
    )

    # Read rate (percentage of bookmarks marked as read)
    read_count = all_bookmarks.filter(unread=False).count()
    read_rate = (
        (read_count / all_bookmarks.count() * 100) if all_bookmarks.count() > 0 else 0
    )

    # Share rate (percentage of bookmarks shared)
    shared_count = all_bookmarks.filter(shared=True).count()
    share_rate = (
        (shared_count / all_bookmarks.count() * 100) if all_bookmarks.count() > 0 else 0
    )

    return {
        "archive_rate": round(archive_rate, 2),
        "read_rate": round(read_rate, 2),
        "share_rate": round(share_rate, 2),
        "productivity_score": round((read_rate + archive_rate) / 2, 2),
    }
