"""Data validation schemas and sanitization."""
from typing import Optional, List
import re


class ValidationError(Exception):
    """Validation error with field info."""
    def __init__(self, field: str, message: str):
        self.field = field
        self.message = message
        super().__init__(f"{field}: {message}")


class Validator:
    """Data validation utilities."""

    MIN_USERNAME_LENGTH = 1
    MAX_USERNAME_LENGTH = 255
    MIN_INTERVAL = 1
    MAX_INTERVAL = 720  # 30 days
    MAX_TARGETS = 10000
    MAX_BATCH_SIZE = 1000

    @staticmethod
    def validate_username(username: str, platform: str) -> str:
        """Validate and sanitize username."""
        if not username or not isinstance(username, str):
            raise ValidationError("username", "Must be non-empty string")

        username = username.strip()

        if len(username) < Validator.MIN_USERNAME_LENGTH:
            raise ValidationError("username", f"Too short (min {Validator.MIN_USERNAME_LENGTH})")

        if len(username) > Validator.MAX_USERNAME_LENGTH:
            raise ValidationError("username", f"Too long (max {Validator.MAX_USERNAME_LENGTH})")

        # Platform-specific validation
        if platform == "instagram":
            if not re.match(r'^[a-zA-Z0-9._-]+$', username):
                raise ValidationError("username", "Invalid Instagram username format")
        elif platform == "x":
            if not re.match(r'^[a-zA-Z0-9_]+$', username):
                raise ValidationError("username", "Invalid X username format (alphanumeric, underscore only)")
        elif platform == "reddit":
            if not re.match(r'^[a-zA-Z0-9_-]{3,20}$', username):
                raise ValidationError("username", "Invalid Reddit username (3-20 chars, alphanumeric, underscore, hyphen)")

        return username

    @staticmethod
    def validate_platform(platform: str) -> str:
        """Validate platform name."""
        valid_platforms = {"instagram", "tiktok", "x", "reddit", "facebook", "threads", "snapchat"}

        if not platform or platform not in valid_platforms:
            raise ValidationError("platform", f"Invalid platform. Valid: {', '.join(valid_platforms)}")

        return platform

    @staticmethod
    def validate_interval(interval: int) -> int:
        """Validate polling interval in hours."""
        if not isinstance(interval, int) or interval < 0:
            raise ValidationError("interval", "Must be positive integer")

        if interval < Validator.MIN_INTERVAL:
            raise ValidationError("interval", f"Too short (min {Validator.MIN_INTERVAL} hour)")

        if interval > Validator.MAX_INTERVAL:
            raise ValidationError("interval", f"Too long (max {Validator.MAX_INTERVAL} hours)")

        return interval

    @staticmethod
    def validate_target_batch(targets: List[dict]) -> List[dict]:
        """Validate batch of targets."""
        if not isinstance(targets, list):
            raise ValidationError("targets", "Must be list")

        if len(targets) > Validator.MAX_BATCH_SIZE:
            raise ValidationError("targets", f"Too many (max {Validator.MAX_BATCH_SIZE})")

        validated = []
        for i, target in enumerate(targets):
            try:
                username = Validator.validate_username(target.get("username"), target.get("platform"))
                platform = Validator.validate_platform(target.get("platform"))
                interval = Validator.validate_interval(target.get("interval", 24))

                validated.append({
                    "username": username,
                    "platform": platform,
                    "interval": interval,
                })
            except ValidationError as e:
                raise ValidationError(f"targets[{i}].{e.field}", e.message)

        return validated

    @staticmethod
    def validate_email(email: str) -> str:
        """Validate email address."""
        if not re.match(r'^[^@]+@[^@]+\.[^@]+$', email):
            raise ValidationError("email", "Invalid email format")
        return email.lower()

    @staticmethod
    def validate_bearer_token(token: str) -> str:
        """Validate API bearer token."""
        if not token or len(token) < 20:
            raise ValidationError("bearer_token", "Token too short or empty")
        return token.strip()

    @staticmethod
    def sanitize_text(text: str, max_length: int = 10000) -> str:
        """Sanitize text input."""
        if not isinstance(text, str):
            return ""

        text = text.strip()
        if len(text) > max_length:
            text = text[:max_length]

        # Remove potential XSS/injection attempts
        text = text.replace("<script>", "").replace("</script>", "")
        text = text.replace("'", "\'").replace('"', '\"')

        return text


class TargetValidator:
    """Target-specific validation."""

    @staticmethod
    def validate_add_target(platform: str, username: str, interval: Optional[int] = None) -> dict:
        """Validate target addition."""
        return {
            "platform": Validator.validate_platform(platform),
            "username": Validator.validate_username(username, platform),
            "interval": Validator.validate_interval(interval or 24),
        }

    @staticmethod
    def validate_delete_target(target_id: int) -> int:
        """Validate target deletion."""
        if not isinstance(target_id, int) or target_id <= 0:
            raise ValidationError("target_id", "Must be positive integer")
        return target_id


class QueryValidator:
    """Query and filter validation."""

    VALID_SORT_FIELDS = {"username", "platform", "added_at", "follower_count", "post_count"}
    VALID_SORT_ORDERS = {"asc", "desc"}

    @staticmethod
    def validate_sort(field: str, order: str = "asc") -> tuple:
        """Validate sort parameters."""
        if field not in QueryValidator.VALID_SORT_FIELDS:
            raise ValidationError("sort_field", f"Invalid field. Valid: {', '.join(QueryValidator.VALID_SORT_FIELDS)}")

        if order.lower() not in QueryValidator.VALID_SORT_ORDERS:
            raise ValidationError("sort_order", f"Invalid order. Valid: {', '.join(QueryValidator.VALID_SORT_ORDERS)}")

        return field, order.lower()

    @staticmethod
    def validate_pagination(limit: int, offset: int) -> tuple:
        """Validate pagination parameters."""
        if not isinstance(limit, int) or limit <= 0 or limit > 1000:
            raise ValidationError("limit", "Must be integer between 1 and 1000")

        if not isinstance(offset, int) or offset < 0:
            raise ValidationError("offset", "Must be non-negative integer")

        return limit, offset

    @staticmethod
    def validate_date_range(start_date: str, end_date: str) -> tuple:
        """Validate date range for queries."""
        import datetime

        try:
            start = datetime.datetime.fromisoformat(start_date)
            end = datetime.datetime.fromisoformat(end_date)
        except ValueError:
            raise ValidationError("date", "Invalid ISO format (YYYY-MM-DD or ISO-8601)")

        if start > end:
            raise ValidationError("date_range", "Start date must be before end date")

        return start_date, end_date
