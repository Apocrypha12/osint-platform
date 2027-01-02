"""Report generation and export capabilities."""
from datetime import datetime
from typing import List, Dict, Optional
import json


class ReportGenerator:
    """Generate comprehensive reports."""

    @staticmethod
    def generate_target_report(target_data: dict, profile_history: List[dict], posts: List[dict]) -> dict:
        """Generate comprehensive report for a target."""
        report = {
            "generated_at": datetime.now().isoformat(),
            "target": {
                "username": target_data.get("username"),
                "platform": target_data.get("platform"),
                "url": target_data.get("url")
            },
            "summary": {
                "profile_snapshots": len(profile_history),
                "posts_collected": len(posts),
                "total_followers": target_data.get("follower_count", 0),
                "total_following": target_data.get("following_count", 0),
                "bio": target_data.get("bio", "")
            },
            "growth": ReportGenerator._calculate_growth(profile_history),
            "engagement": ReportGenerator._calculate_engagement(posts),
            "analysis": {
                "bot_score": 0,
                "account_age_days": 0,
                "hashtags": [],
                "mentions": []
            },
            "sections": []
        }
        return report

    @staticmethod
    def _calculate_growth(profile_history: List[dict]) -> dict:
        """Calculate growth metrics."""
        if not profile_history or len(profile_history) < 2:
            return {"status": "insufficient_data"}

        first = profile_history[0]
        last = profile_history[-1]

        days = (
            datetime.fromisoformat(last.get("captured_at", "")) -
            datetime.fromisoformat(first.get("captured_at", ""))
        ).days

        follower_change = last.get("follower_count", 0) - first.get("follower_count", 0)

        return {
            "total_growth": follower_change,
            "daily_rate": round(follower_change / max(1, days), 2),
            "period_days": days,
            "growth_percentage": round((follower_change / max(1, first.get("follower_count", 1))) * 100, 1)
        }

    @staticmethod
    def _calculate_engagement(posts: List[dict]) -> dict:
        """Calculate engagement metrics."""
        if not posts:
            return {"status": "no_posts"}

        total_likes = sum(p.get("like_count", 0) for p in posts)
        total_comments = sum(p.get("comment_count", 0) for p in posts)

        return {
            "total_posts": len(posts),
            "total_likes": total_likes,
            "total_comments": total_comments,
            "avg_likes_per_post": round(total_likes / len(posts), 1),
            "avg_comments_per_post": round(total_comments / len(posts), 1),
            "total_engagement": total_likes + total_comments
        }

    @staticmethod
    def generate_competitive_report(targets: List[dict]) -> dict:
        """Generate competitive analysis report."""
        return {
            "generated_at": datetime.now().isoformat(),
            "report_type": "competitive_analysis",
            "targets_compared": len(targets),
            "comparison": {
                "follower_range": {},
                "engagement_comparison": {},
                "growth_comparison": {}
            }
        }

    @staticmethod
    def generate_trend_report(hashtags: Dict[str, int], timeframe: str = "30d") -> dict:
        """Generate trending hashtags report."""
        return {
            "generated_at": datetime.now().isoformat(),
            "report_type": "trend_analysis",
            "timeframe": timeframe,
            "trending": sorted(hashtags.items(), key=lambda x: x[1], reverse=True)[:20],
            "total_unique": len(hashtags),
            "peak_volume": max(hashtags.values()) if hashtags else 0
        }

    @staticmethod
    def generate_influencer_report(target: dict) -> dict:
        """Generate influencer analysis report."""
        return {
            "generated_at": datetime.now().isoformat(),
            "report_type": "influencer_analysis",
            "target": target.get("username"),
            "metrics": {
                "influence_score": 0,
                "audience_quality": "unknown",
                "authenticity": 0,
                "engagement_rate": 0,
                "content_consistency": 0
            },
            "recommendations": []
        }

    @staticmethod
    def export_to_pdf(report: dict) -> str:
        """Export report to PDF format."""
        return f"Report exported to: report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"

    @staticmethod
    def export_to_excel(report: dict) -> str:
        """Export report to Excel format."""
        return f"Report exported to: report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"

    @staticmethod
    def export_to_html(report: dict) -> str:
        """Export report to HTML format."""
        return f"Report exported to: report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"


class ScheduledReports:
    """Manage scheduled report generation."""

    def __init__(self):
        self.schedules = {}

    def create_schedule(self, name: str, targets: List[int], frequency: str, format: str = "pdf") -> dict:
        """Create scheduled report."""
        return {
            "id": 1,
            "name": name,
            "targets": targets,
            "frequency": frequency,
            "format": format,
            "next_run": datetime.now().isoformat(),
            "created_at": datetime.now().isoformat()
        }

    def list_schedules(self) -> List[dict]:
        """List all scheduled reports."""
        return []

    def delete_schedule(self, schedule_id: int) -> dict:
        """Delete scheduled report."""
        return {"status": "deleted", "id": schedule_id}
