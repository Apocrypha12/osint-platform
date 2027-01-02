"""Advanced analysis capabilities: URLs, verification, heatmaps."""
from typing import List, Dict, Optional
from datetime import datetime
import re


class URLAnalysis:
    """Analyze URLs and links found in profiles."""

    @staticmethod
    def extract_urls(text: str) -> List[str]:
        """Extract URLs from text."""
        url_pattern = r'https?://(?:www\.)?[-a-zA-Z0-9@:%._\+~#=]{1,256}\.[a-zA-Z0-9()]{1,6}\b(?:[-a-zA-Z0-9()@:%_\+.~#?&/=]*)'
        return re.findall(url_pattern, text)

    @staticmethod
    def find_profile_urls(bio: str, profile_data: dict) -> List[dict]:
        """Find and categorize URLs in profile."""
        urls = URLAnalysis.extract_urls(bio or "")

        categorized = []
        for url in urls:
            category = URLAnalysis._categorize_url(url)
            categorized.append({
                "url": url,
                "category": category,
                "safe": not URLAnalysis._is_suspicious(url)
            })

        return categorized

    @staticmethod
    def _categorize_url(url: str) -> str:
        """Categorize URL type."""
        if any(domain in url for domain in ["facebook.com", "instagram.com", "twitter.com", "x.com", "tiktok.com"]):
            return "social_media"
        elif any(domain in url for domain in ["amazon.com", "ebay.com", "etsy.com", "shop"]):
            return "ecommerce"
        elif any(domain in url for domain in ["linkedin.com", "github.com", "portfolio"]):
            return "professional"
        elif any(domain in url for domain in ["patreon.com", "onlyfans.com", "buy", "donate"]):
            return "monetization"
        else:
            return "other"

    @staticmethod
    def _is_suspicious(url: str) -> bool:
        """Check if URL appears suspicious."""
        suspicious_patterns = [
            "bit.ly", "tinyurl", "short", "spam", "click", "ad", "redirector",
            "phishing", "malware", "virus", "tracking"
        ]

        return any(pattern in url.lower() for pattern in suspicious_patterns)


class VerificationTracking:
    """Track account verification status."""

    @staticmethod
    def track_verification_changes(profile_history: List[dict]) -> List[dict]:
        """Track verification status changes over time."""
        changes = []

        for i in range(1, len(profile_history)):
            prev_verified = profile_history[i-1].get("is_verified", False)
            curr_verified = profile_history[i].get("is_verified", False)

            if prev_verified != curr_verified:
                changes.append({
                    "date": profile_history[i].get("captured_at"),
                    "action": "verified" if curr_verified else "unverified",
                    "profile": profile_history[i]
                })

        return changes


class EngagementHeatmap:
    """Generate engagement heatmap for analysis."""

    @staticmethod
    def generate_hourly_heatmap(posts: List[dict]) -> dict:
        """Generate hourly posting/engagement heatmap."""
        heatmap = {f"hour_{h:02d}": 0 for h in range(24)}

        for post in posts:
            if post.get("taken_at"):
                try:
                    dt = datetime.fromisoformat(post["taken_at"])
                    hour_key = f"hour_{dt.hour:02d}"
                    engagement = post.get("like_count", 0) + post.get("comment_count", 0)
                    heatmap[hour_key] += engagement
                except:
                    pass

        return heatmap

    @staticmethod
    def generate_daily_heatmap(posts: List[dict]) -> dict:
        """Generate daily (day of week) posting pattern."""
        days = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
        heatmap = {day: 0 for day in days}

        for post in posts:
            if post.get("taken_at"):
                try:
                    dt = datetime.fromisoformat(post["taken_at"])
                    day_name = days[dt.weekday()]
                    heatmap[day_name] += 1
                except:
                    pass

        return heatmap


class MentionTracking:
    """Track mentions and references."""

    @staticmethod
    def extract_mentions(text: str) -> List[str]:
        """Extract @mentions from text."""
        mention_pattern = r'@([a-zA-Z0-9_]{1,30})'
        return re.findall(mention_pattern, text or "")

    @staticmethod
    def find_mutual_follows(profile1_followers: List[str], profile2_followers: List[str]) -> int:
        """Find mutual followers between two accounts."""
        return len(set(profile1_followers) & set(profile2_followers))

    @staticmethod
    def track_mentioned_accounts(posts: List[dict]) -> dict:
        """Find and aggregate mentioned accounts."""
        mentions = {}

        for post in posts:
            caption = post.get("caption", "")
            mentioned = MentionTracking.extract_mentions(caption)

            for mention in mentioned:
                if mention not in mentions:
                    mentions[mention] = 0
                mentions[mention] += 1

        # Sort by frequency
        return dict(sorted(mentions.items(), key=lambda x: x[1], reverse=True))


class HashtagAnalysis:
    """Analyze hashtag usage patterns."""

    @staticmethod
    def extract_hashtags(text: str) -> List[str]:
        """Extract hashtags from text."""
        hashtag_pattern = r'#([a-zA-Z0-9_]{1,30})'
        return re.findall(hashtag_pattern, text or "")

    @staticmethod
    def analyze_hashtag_usage(posts: List[dict]) -> dict:
        """Analyze hashtag usage patterns."""
        hashtags = {}

        for post in posts:
            caption = post.get("caption", "")
            tags = HashtagAnalysis.extract_hashtags(caption)

            for tag in tags:
                if tag not in hashtags:
                    hashtags[tag] = {"count": 0, "avg_engagement": 0, "posts": []}

                hashtags[tag]["count"] += 1
                engagement = post.get("like_count", 0) + post.get("comment_count", 0)
                hashtags[tag]["avg_engagement"] += engagement
                hashtags[tag]["posts"].append(post.get("post_id"))

        # Calculate averages
        for tag in hashtags:
            if hashtags[tag]["count"] > 0:
                hashtags[tag]["avg_engagement"] /= hashtags[tag]["count"]

        # Sort by usage
        return dict(sorted(hashtags.items(), key=lambda x: x[1]["count"], reverse=True))

    @staticmethod
    def find_trending_hashtags(profiles: List[dict], posts: List[dict]) -> List[dict]:
        """Find trending hashtags used by profiles."""
        all_hashtags = {}

        for post in posts:
            tags = HashtagAnalysis.extract_hashtags(post.get("caption", ""))
            for tag in tags:
                all_hashtags[tag] = all_hashtags.get(tag, 0) + 1

        trending = sorted(all_hashtags.items(), key=lambda x: x[1], reverse=True)[:20]

        return [{"hashtag": tag, "usage_count": count} for tag, count in trending]


class AccountGrowthAnalysis:
    """Analyze account growth patterns."""

    @staticmethod
    def calculate_growth_rate(profile_history: List[dict]) -> dict:
        """Calculate follower growth rate."""
        if len(profile_history) < 2:
            return {"growth_rate": 0, "data_points": len(profile_history)}

        first = profile_history[0]
        last = profile_history[-1]

        days_elapsed = (
            datetime.fromisoformat(last.get("captured_at", "")) -
            datetime.fromisoformat(first.get("captured_at", ""))
        ).days

        follower_change = last.get("follower_count", 0) - first.get("follower_count", 0)

        if days_elapsed == 0:
            daily_rate = 0
        else:
            daily_rate = follower_change / days_elapsed

        return {
            "total_growth": follower_change,
            "daily_growth_rate": round(daily_rate, 2),
            "period_days": days_elapsed,
            "start_followers": first.get("follower_count"),
            "end_followers": last.get("follower_count")
        }

    @staticmethod
    def detect_growth_spikes(profile_history: List[dict]) -> List[dict]:
        """Detect unusual growth spikes."""
        spikes = []

        for i in range(1, len(profile_history)):
            prev_followers = profile_history[i-1].get("follower_count", 0)
            curr_followers = profile_history[i].get("follower_count", 0)

            increase = curr_followers - prev_followers

            # Detect spikes > 500 followers or > 20% growth
            threshold = max(500, prev_followers * 0.2)

            if increase > threshold:
                spikes.append({
                    "date": profile_history[i].get("captured_at"),
                    "follower_increase": increase,
                    "percentage_increase": round((increase / prev_followers * 100) if prev_followers > 0 else 0, 1),
                    "from": prev_followers,
                    "to": curr_followers
                })

        return spikes
