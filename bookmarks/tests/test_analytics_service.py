from datetime import datetime, timedelta
from django.test import TestCase
from django.contrib.auth.models import User
from django.utils import timezone

from bookmarks.models import Bookmark, Tag
from bookmarks.services.analytics import get_bookmark_analytics


class AnalyticsServiceTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="testuser", email="test@example.com", password="testpass"
        )

        # Create some test bookmarks
        now = timezone.now()
        self.bookmark1 = Bookmark.objects.create(
            url="https://example.com",
            title="Example Site",
            description="A test bookmark",
            notes="Some notes",
            date_added=now - timedelta(days=5),
            date_modified=now - timedelta(days=5),
            owner=self.user,
            unread=False,
            shared=True,
        )

        self.bookmark2 = Bookmark.objects.create(
            url="https://test.com",
            title="Test Site",
            description="Another test bookmark",
            date_added=now - timedelta(days=10),
            date_modified=now - timedelta(days=10),
            owner=self.user,
            unread=True,
            is_archived=True,
        )

        # Create tags
        self.tag1 = Tag.objects.create(name="python", date_added=now, owner=self.user)
        self.tag2 = Tag.objects.create(name="django", date_added=now, owner=self.user)

        # Add tags to bookmarks
        self.bookmark1.tags.add(self.tag1, self.tag2)
        self.bookmark2.tags.add(self.tag1)

    def test_get_bookmark_analytics_overview(self):
        """Test that analytics returns correct overview statistics."""
        analytics_data = get_bookmark_analytics(self.user, days=30)

        self.assertEqual(analytics_data["overview"]["total_bookmarks"], 2)
        self.assertEqual(analytics_data["overview"]["recent_bookmarks"], 2)
        self.assertEqual(analytics_data["overview"]["unread_bookmarks"], 1)
        self.assertEqual(analytics_data["overview"]["shared_bookmarks"], 1)
        self.assertEqual(analytics_data["overview"]["archived_bookmarks"], 1)
        self.assertEqual(analytics_data["overview"]["active_bookmarks"], 1)

    def test_get_bookmark_analytics_tag_analytics(self):
        """Test that analytics returns correct tag statistics."""
        analytics_data = get_bookmark_analytics(self.user, days=30)

        tag_analytics = analytics_data["tag_analytics"]
        self.assertEqual(tag_analytics["total_unique_tags"], 2)
        self.assertEqual(tag_analytics["untagged_bookmarks"], 0)
        self.assertEqual(tag_analytics["average_tags_per_bookmark"], 1.5)

        # Check most used tags
        most_used_tags = tag_analytics["most_used_tags"]
        self.assertEqual(len(most_used_tags), 2)
        self.assertEqual(most_used_tags[0]["name"], "python")
        self.assertEqual(most_used_tags[0]["count"], 2)
        self.assertEqual(most_used_tags[1]["name"], "django")
        self.assertEqual(most_used_tags[1]["count"], 1)

    def test_get_bookmark_analytics_domain_analytics(self):
        """Test that analytics returns correct domain statistics."""
        analytics_data = get_bookmark_analytics(self.user, days=30)

        domain_analytics = analytics_data["domain_analytics"]
        self.assertEqual(domain_analytics["total_unique_domains"], 2)

        # Check most bookmarked domains
        most_bookmarked = domain_analytics["most_bookmarked_domains"]
        self.assertEqual(len(most_bookmarked), 2)
        self.assertEqual(most_bookmarked[0]["domain"], "example.com")
        self.assertEqual(most_bookmarked[0]["count"], 1)
        self.assertEqual(most_bookmarked[1]["domain"], "test.com")
        self.assertEqual(most_bookmarked[1]["count"], 1)

    def test_get_bookmark_analytics_reading_habits(self):
        """Test that analytics returns correct reading habit statistics."""
        analytics_data = get_bookmark_analytics(self.user, days=30)

        reading_habits = analytics_data["reading_habits"]
        self.assertEqual(reading_habits["bookmarks_with_notes"], 1)
        self.assertEqual(reading_habits["bookmarks_with_descriptions"], 2)
        self.assertEqual(reading_habits["note_usage_percentage"], 50.0)

    def test_get_bookmark_analytics_productivity_metrics(self):
        """Test that analytics returns correct productivity metrics."""
        analytics_data = get_bookmark_analytics(self.user, days=30)

        productivity = analytics_data["productivity_metrics"]
        self.assertEqual(productivity["read_rate"], 50.0)
        self.assertEqual(productivity["archive_rate"], 50.0)
        self.assertEqual(productivity["share_rate"], 50.0)
        self.assertEqual(productivity["productivity_score"], 50.0)

    def test_get_bookmark_analytics_time_filtering(self):
        """Test that analytics respects time filtering."""
        # Test with 5 days (should include both bookmarks)
        analytics_data = get_bookmark_analytics(self.user, days=5)
        self.assertEqual(analytics_data["overview"]["recent_bookmarks"], 1)

        # Test with 15 days (should include both bookmarks)
        analytics_data = get_bookmark_analytics(self.user, days=15)
        self.assertEqual(analytics_data["overview"]["recent_bookmarks"], 2)
