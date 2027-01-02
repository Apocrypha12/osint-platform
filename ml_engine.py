"""Machine learning engine for pattern detection."""
from typing import List, Dict, Tuple
from datetime import datetime


class PatternDetector:
    """Detect patterns in user behavior."""

    @staticmethod
    def detect_posting_pattern(posts: List[dict]) -> dict:
        """Detect posting patterns."""
        if not posts:
            return {"pattern": "unknown"}

        hours = {}
        days = {}

        for post in posts:
            if post.get("taken_at"):
                try:
                    dt = datetime.fromisoformat(post["taken_at"])
                    hour = dt.hour
                    day = dt.weekday()

                    hours[hour] = hours.get(hour, 0) + 1
                    days[day] = days.get(day, 0) + 1
                except:
                    pass

        peak_hour = max(hours.items(), key=lambda x: x[1])[0] if hours else None
        peak_day = max(days.items(), key=lambda x: x[1])[0] if days else None

        return {
            "peak_posting_hour": peak_hour,
            "peak_posting_day": peak_day,
            "consistency_score": PatternDetector._calculate_consistency(hours),
            "post_frequency": len(posts) / 30 if posts else 0  # Per day estimate
        }

    @staticmethod
    def _calculate_consistency(distribution: Dict) -> float:
        """Calculate consistency score (0-100)."""
        if not distribution:
            return 0

        total = sum(distribution.values())
        max_val = max(distribution.values())

        return round((max_val / total) * 100, 1)

    @staticmethod
    def detect_engagement_pattern(posts: List[dict]) -> dict:
        """Detect engagement patterns."""
        if not posts:
            return {"pattern": "unknown"}

        likes = [p.get("like_count", 0) for p in posts]
        comments = [p.get("comment_count", 0) for p in posts]

        return {
            "avg_likes": sum(likes) / len(likes) if likes else 0,
            "avg_comments": sum(comments) / len(comments) if comments else 0,
            "engagement_volatility": PatternDetector._calculate_volatility(likes + comments),
            "peak_engagement_hour": None
        }

    @staticmethod
    def _calculate_volatility(values: List[float]) -> float:
        """Calculate volatility in engagement."""
        if len(values) < 2:
            return 0

        mean = sum(values) / len(values)
        variance = sum((x - mean) ** 2 for x in values) / len(values)

        return round((variance ** 0.5), 2)


class AnomalyDetector:
    """Detect anomalies in account behavior."""

    @staticmethod
    def detect_anomalies(profile_history: List[dict], posts: List[dict]) -> List[dict]:
        """Detect anomalous activities."""
        anomalies = []

        # Follower spike detection
        follower_anomalies = AnomalyDetector._detect_follower_spikes(profile_history)
        anomalies.extend(follower_anomalies)

        # Posting behavior anomalies
        post_anomalies = AnomalyDetector._detect_posting_anomalies(posts)
        anomalies.extend(post_anomalies)

        return anomalies

    @staticmethod
    def _detect_follower_spikes(profile_history: List[dict]) -> List[dict]:
        """Detect abnormal follower count changes."""
        anomalies = []

        for i in range(1, len(profile_history)):
            prev = profile_history[i-1].get("follower_count", 0)
            curr = profile_history[i].get("follower_count", 0)
            change = curr - prev

            # Flagged if > 1000 followers or > 25% change
            if change > 1000 or (prev > 0 and change / prev > 0.25):
                anomalies.append({
                    "type": "follower_spike",
                    "date": profile_history[i].get("captured_at"),
                    "change": change,
                    "severity": "high" if change > 5000 else "medium"
                })

        return anomalies

    @staticmethod
    def _detect_posting_anomalies(posts: List[dict]) -> List[dict]:
        """Detect abnormal posting patterns."""
        anomalies = []

        if len(posts) < 5:
            return anomalies

        # Calculate average time between posts
        dates = []
        for post in posts:
            if post.get("taken_at"):
                try:
                    dates.append(datetime.fromisoformat(post["taken_at"]))
                except:
                    pass

        if len(dates) < 2:
            return anomalies

        dates.sort()
        intervals = [(dates[i+1] - dates[i]).days for i in range(len(dates)-1)]

        avg_interval = sum(intervals) / len(intervals)

        # Flag if posting is much more frequent than average
        for interval in intervals:
            if interval < avg_interval * 0.1:  # 10x faster than average
                anomalies.append({
                    "type": "posting_surge",
                    "severity": "medium",
                    "interval_days": interval
                })

        return anomalies


class PredictionEngine:
    """Predict future behavior."""

    @staticmethod
    def predict_next_milestone(profile: dict, profile_history: List[dict]) -> dict:
        """Predict when next follower milestone will be reached."""
        if len(profile_history) < 2:
            return {"status": "insufficient_data"}

        first = profile_history[0]
        last = profile_history[-1]

        days_elapsed = (
            datetime.fromisoformat(last.get("captured_at", "")) -
            datetime.fromisoformat(first.get("captured_at", ""))
        ).days

        if days_elapsed == 0:
            return {"status": "no_time_passed"}

        growth_rate = (last.get("follower_count", 0) - first.get("follower_count", 0)) / days_elapsed
        current = profile.get("follower_count", 0)

        milestones = [10000, 50000, 100000, 500000, 1000000]
        next_milestone = next((m for m in milestones if m > current), None)

        if not next_milestone or growth_rate <= 0:
            return {"status": "unknown"}

        days_to_milestone = (next_milestone - current) / growth_rate

        return {
            "next_milestone": next_milestone,
            "current_followers": current,
            "estimated_days": round(days_to_milestone, 0),
            "daily_growth": round(growth_rate, 2)
        }

    @staticmethod
    def predict_account_quality(profile: dict, posts: List[dict]) -> float:
        """Predict account quality score (0-100)."""
        score = 50  # Base score

        # Follower ratio quality
        followers = profile.get("follower_count", 0)
        following = profile.get("following_count", 1)

        if followers > following:
            score += 15
        elif followers < following * 0.5:
            score -= 10

        # Engagement quality
        if posts:
            avg_engagement = sum(
                (p.get("like_count", 0) + p.get("comment_count", 0)) / max(1, followers)
                for p in posts
            ) / len(posts)

            if avg_engagement > 0.05:  # 5% engagement
                score += 20
            elif avg_engagement < 0.01:
                score -= 15

        # Account age quality
        if profile.get("created_at"):
            age_days = (datetime.now() - datetime.fromisoformat(profile["created_at"])).days
            if age_days > 365:
                score += 10
            elif age_days < 30:
                score -= 20

        return min(100, max(0, score))
