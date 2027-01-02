"""Advanced OSINT analysis capabilities."""
from typing import List, Dict, Optional
from datetime import datetime, timedelta
import re


class CrossPlatformLinking:
    """Link accounts across platforms."""

    @staticmethod
    def find_variations(username: str) -> List[str]:
        """Generate username variations to search across platforms."""
        variations = [username]

        # Common variations
        variations.extend([
            username.replace("_", ""),
            username.replace("_", "."),
            username.replace("-", ""),
            username.replace("_", "-"),
            username + "123",
            username + "2024",
            "mr_" + username,
            username + "_official",
            username + "real",
        ])

        # Number variations
        if username[-1].isdigit():
            variations.append(username[:-1])

        # Case variations
        variations.extend([username.lower(), username.upper(), username.title()])

        return list(set(variations))

    @staticmethod
    def find_patterns(profiles: List[dict]) -> dict:
        """Find linking patterns across profiles."""
        patterns = {
            "bio_mentions": [],
            "url_matches": [],
            "email_patterns": [],
            "phone_patterns": [],
            "location_matches": [],
            "profile_picture_hashes": []
        }

        emails = []
        phones = []
        locations = []

        # Extract contact info
        for profile in profiles:
            bio = profile.get("bio", "")

            # Email extraction
            email_pattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
            emails.extend(re.findall(email_pattern, bio))

            # Phone extraction (basic)
            phone_pattern = r'\+?1?\s*\(?(\d{3})\)?[\s.-]?(\d{3})[\s.-]?(\d{4})'
            phones.extend(re.findall(phone_pattern, bio))

            # Location extraction
            if "location" in profile:
                locations.append(profile["location"])

        patterns["email_patterns"] = list(set(emails))
        patterns["phone_patterns"] = list(set(phones))
        patterns["location_matches"] = list(set(locations))

        return patterns


class BotDetection:
    """Detect bot/fake accounts."""

    @staticmethod
    def calculate_bot_score(profile: dict, posts: List[dict] = None) -> dict:
        """Calculate likelihood of account being a bot."""
        score = 0
        indicators = []

        # Check follower/following ratio (extreme ratios suggest bot)
        followers = profile.get("follower_count", 0)
        following = profile.get("following_count", 0)

        if following > 0:
            ratio = followers / following
            if ratio > 100 or ratio < 0.01:
                score += 15
                indicators.append("Extreme follow ratio")

        # New account check
        if profile.get("created_at"):
            age_days = (datetime.now() - datetime.fromisoformat(profile["created_at"])).days
            if age_days < 30:
                score += 10
                indicators.append("Very new account")

        # Generic profile picture (many bots use generic images)
        if not profile.get("avatar_url"):
            score += 5
            indicators.append("No profile picture")

        # Generic bio
        bio = (profile.get("bio") or "").lower()
        generic_words = ["follow", "follower", "check dm", "dm for", "instagram"]
        if bio and sum(1 for word in generic_words if word in bio) > 2:
            score += 10
            indicators.append("Generic bio")

        # Check posting pattern (suspicious timing patterns)
        if posts:
            posting_times = [datetime.fromisoformat(p.get("taken_at", "")) for p in posts if p.get("taken_at")]

            if len(posting_times) > 5:
                # Check for automated posting (same times each day)
                hours = [t.hour for t in posting_times]
                if len(set(hours)) < len(hours) * 0.3:  # Many posts at exact same hour
                    score += 15
                    indicators.append("Possible automation pattern")

        return {
            "bot_score": min(100, score),
            "is_likely_bot": score > 50,
            "indicators": indicators,
            "confidence": min(100, len(indicators) * 20)
        }


class AccountTimeline:
    """Generate account activity timeline."""

    @staticmethod
    def build_timeline(profile_history: List[dict], posts: List[dict]) -> dict:
        """Build comprehensive account timeline."""
        timeline = {
            "account_created": None,
            "first_post": None,
            "last_post": None,
            "major_events": [],
            "milestones": [],
            "activity_heatmap": {}
        }

        # Account creation
        if profile_history and profile_history[0].get("captured_at"):
            timeline["account_created"] = profile_history[0]["captured_at"]

        # Post timeline
        if posts:
            post_dates = [p.get("taken_at") for p in posts if p.get("taken_at")]
            if post_dates:
                post_dates.sort()
                timeline["first_post"] = post_dates[0]
                timeline["last_post"] = post_dates[-1]

        # Major events (follower count spikes, etc.)
        for i in range(1, len(profile_history)):
            prev = profile_history[i-1]
            curr = profile_history[i]

            follower_change = curr.get("follower_count", 0) - prev.get("follower_count", 0)

            if abs(follower_change) > 1000:
                timeline["major_events"].append({
                    "date": curr.get("captured_at"),
                    "event": f"Follower change: {follower_change:+d}",
                    "follower_count": curr.get("follower_count")
                })

        # Milestones
        milestones = [1000, 10000, 100000, 1000000]
        for milestone in milestones:
            for profile in profile_history:
                if profile.get("follower_count", 0) >= milestone:
                    timeline["milestones"].append({
                        "milestone": milestone,
                        "reached_at": profile.get("captured_at"),
                        "follower_count": profile.get("follower_count")
                    })
                    break

        return timeline


class EngagementBenchmarking:
    """Benchmark engagement metrics."""

    @staticmethod
    def calculate_engagement_rate(profile: dict, posts: List[dict]) -> dict:
        """Calculate engagement metrics."""
        followers = profile.get("follower_count", 1)

        if not posts:
            return {"engagement_rate": 0, "avg_likes_per_post": 0, "avg_comments_per_post": 0}

        total_likes = sum(p.get("like_count", 0) for p in posts)
        total_comments = sum(p.get("comment_count", 0) for p in posts)
        post_count = len(posts)

        avg_likes = total_likes / post_count if post_count > 0 else 0
        avg_comments = total_comments / post_count if post_count > 0 else 0

        engagement_rate = ((total_likes + total_comments) / (followers * post_count)) * 100 if post_count > 0 else 0

        return {
            "engagement_rate": round(engagement_rate, 2),
            "avg_likes_per_post": round(avg_likes, 2),
            "avg_comments_per_post": round(avg_comments, 2),
            "total_engagement": total_likes + total_comments,
            "post_count": post_count
        }


class AccountComparison:
    """Compare multiple accounts."""

    @staticmethod
    def compare_accounts(profiles: List[dict]) -> dict:
        """Compare similar accounts."""
        if not profiles:
            return {}

        comparison = {
            "count": len(profiles),
            "follower_stats": {
                "min": min(p.get("follower_count", 0) for p in profiles),
                "max": max(p.get("follower_count", 0) for p in profiles),
                "avg": sum(p.get("follower_count", 0) for p in profiles) / len(profiles)
            },
            "activity_stats": {
                "avg_posts": sum(p.get("post_count", 0) for p in profiles) / len(profiles),
                "avg_following": sum(p.get("following_count", 0) for p in profiles) / len(profiles)
            }
        }

        return comparison


class DuplicateDetection:
    """Detect duplicate/cloned accounts."""

    @staticmethod
    def find_duplicates(profiles: List[dict]) -> List[dict]:
        """Find likely duplicate accounts."""
        duplicates = []

        for i, profile1 in enumerate(profiles):
            for profile2 in profiles[i+1:]:
                similarity = DuplicateDetection._calculate_similarity(profile1, profile2)

                if similarity > 70:
                    duplicates.append({
                        "account1": profile1.get("username"),
                        "account2": profile2.get("username"),
                        "similarity_score": similarity,
                        "possible_clone": similarity > 85
                    })

        return duplicates

    @staticmethod
    def _calculate_similarity(profile1: dict, profile2: dict) -> float:
        """Calculate profile similarity (0-100)."""
        score = 0

        # Bio similarity
        bio1 = (profile1.get("bio") or "").lower()
        bio2 = (profile2.get("bio") or "").lower()

        if bio1 and bio2 and bio1 == bio2:
            score += 30

        # Display name similarity
        name1 = (profile1.get("display_name") or "").lower()
        name2 = (profile2.get("display_name") or "").lower()

        if name1 and name2 and name1 == name2:
            score += 20

        # Avatar similarity (would need image hash comparison)
        if profile1.get("avatar_url") == profile2.get("avatar_url"):
            score += 30

        # Follower ratio similarity
        if profile1.get("follower_count") and profile2.get("follower_count"):
            ratio_diff = abs(
                profile1.get("follower_count", 0) / max(1, profile1.get("following_count", 1)) -
                profile2.get("follower_count", 0) / max(1, profile2.get("following_count", 1))
            )
            if ratio_diff < 0.5:
                score += 20

        return min(100, score)


class GeoLocationAnalysis:
    """Analyze geolocation data."""

    @staticmethod
    def extract_locations(profiles: List[dict]) -> dict:
        """Extract and aggregate location data."""
        locations = {}

        for profile in profiles:
            location = profile.get("location") or "Unknown"

            if location not in locations:
                locations[location] = {"count": 0, "profiles": []}

            locations[location]["count"] += 1
            locations[location]["profiles"].append(profile.get("username"))

        return locations

    @staticmethod
    def detect_location_changes(profile_history: List[dict]) -> List[dict]:
        """Track location changes over time."""
        changes = []

        for i in range(1, len(profile_history)):
            prev_loc = profile_history[i-1].get("location")
            curr_loc = profile_history[i].get("location")

            if prev_loc != curr_loc:
                changes.append({
                    "date": profile_history[i].get("captured_at"),
                    "from": prev_loc,
                    "to": curr_loc
                })

        return changes
