"""User management and authentication."""
from datetime import datetime, timedelta
from typing import Optional, List
import hashlib
import secrets


class UserRole:
    """User roles and permissions."""

    ROLES = {
        "admin": {
            "permissions": [
                "read:all", "write:all", "delete:all",
                "manage:users", "manage:api_keys", "manage:webhooks",
                "view:logs", "view:audit", "manage:settings"
            ]
        },
        "investigator": {
            "permissions": [
                "read:all", "write:targets", "write:notes",
                "read:reports", "export:data", "create:api_keys"
            ]
        },
        "viewer": {
            "permissions": [
                "read:all", "read:reports"
            ]
        },
        "analyst": {
            "permissions": [
                "read:all", "write:targets", "write:notes",
                "read:reports", "export:data", "create:analysis"
            ]
        }
    }

    @staticmethod
    def get_role(role_name: str) -> dict:
        """Get role permissions."""
        return UserRole.ROLES.get(role_name, {})

    @staticmethod
    def has_permission(role: str, permission: str) -> bool:
        """Check if role has permission."""
        role_info = UserRole.ROLES.get(role, {})
        return permission in role_info.get("permissions", [])


class User:
    """User account management."""

    def __init__(self, user_id: int, email: str, role: str):
        self.user_id = user_id
        self.email = email
        self.role = role
        self.created_at = datetime.now().isoformat()
        self.last_login = None
        self.is_active = True
        self.mfa_enabled = False

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "id": self.user_id,
            "email": self.email,
            "role": self.role,
            "created_at": self.created_at,
            "last_login": self.last_login,
            "is_active": self.is_active,
            "mfa_enabled": self.mfa_enabled
        }


class AuthenticationManager:
    """Handle user authentication."""

    def __init__(self):
        self.sessions = {}
        self.tokens = {}

    def hash_password(self, password: str) -> str:
        """Hash password using SHA256."""
        salt = secrets.token_hex(32)
        pwd_hash = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 100000)
        return f"{salt}${pwd_hash.hex()}"

    def verify_password(self, password: str, hashed: str) -> bool:
        """Verify password."""
        try:
            salt, pwd_hash = hashed.split('$')
            new_hash = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 100000)
            return new_hash.hex() == pwd_hash
        except:
            return False

    def create_session(self, user_id: int, ip_address: str) -> str:
        """Create user session."""
        session_token = secrets.token_urlsafe(32)
        self.sessions[session_token] = {
            "user_id": user_id,
            "created_at": datetime.now(),
            "last_activity": datetime.now(),
            "ip_address": ip_address,
            "user_agent": ""
        }
        return session_token

    def validate_session(self, session_token: str, timeout_minutes: int = 30) -> Optional[int]:
        """Validate session token."""
        if session_token not in self.sessions:
            return None

        session = self.sessions[session_token]
        age = (datetime.now() - session["last_activity"]).total_seconds() / 60

        if age > timeout_minutes:
            del self.sessions[session_token]
            return None

        session["last_activity"] = datetime.now()
        return session["user_id"]

    def revoke_session(self, session_token: str) -> bool:
        """Revoke session."""
        if session_token in self.sessions:
            del self.sessions[session_token]
            return True
        return False

    def create_api_token(self, user_id: int, name: str, scopes: List[str]) -> dict:
        """Create API token."""
        token = secrets.token_urlsafe(32)
        self.tokens[token] = {
            "user_id": user_id,
            "name": name,
            "scopes": scopes,
            "created_at": datetime.now().isoformat(),
            "last_used": None,
            "is_active": True
        }
        return {
            "token": f"osint_{token}",
            "created_at": self.tokens[token]["created_at"]
        }

    def validate_api_token(self, token: str) -> Optional[dict]:
        """Validate API token."""
        if not token.startswith("osint_"):
            return None

        token_key = token[6:]  # Remove 'osint_' prefix

        if token_key not in self.tokens:
            return None

        token_data = self.tokens[token_key]

        if not token_data["is_active"]:
            return None

        token_data["last_used"] = datetime.now().isoformat()
        return token_data


class MFAManager:
    """Multi-factor authentication."""

    def __init__(self):
        self.otp_secrets = {}

    def generate_secret(self, user_id: int) -> str:
        """Generate MFA secret."""
        secret = secrets.token_urlsafe(32)
        self.otp_secrets[user_id] = {
            "secret": secret,
            "verified": False,
            "created_at": datetime.now().isoformat()
        }
        return secret

    def verify_mfa(self, user_id: int, code: str) -> bool:
        """Verify MFA code."""
        if user_id not in self.otp_secrets:
            return False

        # In production, use TOTP library
        return len(code) == 6 and code.isdigit()

    def enable_mfa(self, user_id: int) -> dict:
        """Enable MFA for user."""
        return {
            "user_id": user_id,
            "mfa_enabled": True,
            "backup_codes": [secrets.token_urlsafe(8) for _ in range(10)]
        }


class AuditLog:
    """Audit logging for compliance."""

    def __init__(self):
        self.logs = []

    def log_action(self, user_id: int, action: str, resource: str, details: dict) -> None:
        """Log user action."""
        self.logs.append({
            "timestamp": datetime.now().isoformat(),
            "user_id": user_id,
            "action": action,
            "resource": resource,
            "details": details,
            "status": "success"
        })

    def get_audit_trail(self, user_id: Optional[int] = None, days: int = 30) -> List[dict]:
        """Get audit trail."""
        cutoff = datetime.now() - timedelta(days=days)

        logs = self.logs
        if user_id:
            logs = [log for log in logs if log["user_id"] == user_id]

        return logs
