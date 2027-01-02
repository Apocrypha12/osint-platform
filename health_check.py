"""System health check and diagnostics."""
from pathlib import Path
from datetime import datetime, timedelta
import os
import sys


class HealthCheck:
    """System health and diagnostics."""

    def __init__(self, db_path: Path = Path("osint.db")):
        self.db_path = db_path
        self.checks = {}

    def check_database(self) -> dict:
        """Check database health."""
        status = {"status": "unknown", "message": "", "details": {}}

        try:
            if not self.db_path.exists():
                status["status"] = "error"
                status["message"] = f"Database not found: {self.db_path}"
                return status

            db_size = self.db_path.stat().st_size
            status["details"]["size_mb"] = db_size / (1024 * 1024)

            # Try to connect
            from db import connect
            conn = connect(str(self.db_path))

            # Check tables exist
            tables = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()

            status["details"]["table_count"] = len(tables)
            status["details"]["tables"] = [t[0] for t in tables]

            # Count records
            for table in ["targets", "profile_snapshots", "posts", "comments"]:
                try:
                    count = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
                    status["details"][f"{table}_count"] = count
                except:
                    pass

            conn.close()
            status["status"] = "ok"
            status["message"] = f"Database healthy ({status['details']['size_mb']:.1f} MB)"

        except Exception as e:
            status["status"] = "error"
            status["message"] = str(e)

        return status

    def check_storage(self) -> dict:
        """Check available disk space."""
        status = {"status": "ok", "message": "", "details": {}}

        try:
            import shutil

            total, used, free = shutil.disk_usage("/")

            status["details"]["total_gb"] = total / (1024**3)
            status["details"]["used_gb"] = used / (1024**3)
            status["details"]["free_gb"] = free / (1024**3)
            status["details"]["usage_percent"] = (used / total) * 100

            if status["details"]["usage_percent"] > 90:
                status["status"] = "warning"
                status["message"] = f"Disk {status['details']['usage_percent']:.1f}% full"
            elif status["details"]["free_gb"] < 1:
                status["status"] = "error"
                status["message"] = "Less than 1 GB free"
            else:
                status["message"] = f"{status['details']['free_gb']:.1f} GB free"

        except Exception as e:
            status["status"] = "error"
            status["message"] = str(e)

        return status

    def check_environment(self) -> dict:
        """Check environment configuration."""
        status = {"status": "ok", "message": "", "details": {}}

        try:
            status["details"]["python_version"] = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
            status["details"]["platform"] = sys.platform
            status["details"]["pid"] = os.getpid()

            # Check required modules
            required_modules = ["sqlite3", "requests", "pathlib"]
            missing = []

            for module in required_modules:
                try:
                    __import__(module)
                except ImportError:
                    missing.append(module)

            status["details"]["missing_modules"] = missing

            if missing:
                status["status"] = "warning"
                status["message"] = f"Missing modules: {', '.join(missing)}"
            else:
                status["message"] = f"Python {status['details']['python_version']} - all required modules present"

        except Exception as e:
            status["status"] = "error"
            status["message"] = str(e)

        return status

    def check_credentials(self) -> dict:
        """Check API credentials."""
        status = {"status": "ok", "message": "", "details": {}}

        try:
            creds = {}

            # Check X/Twitter
            if os.environ.get("X_BEARER_TOKEN"):
                creds["x_configured"] = True

            # Check Reddit
            if os.environ.get("REDDIT_CLIENT_ID"):
                creds["reddit_configured"] = True

            # Check Telegram
            if os.environ.get("TELEGRAM_BOT_TOKEN"):
                creds["telegram_configured"] = True

            status["details"] = creds

            if not creds:
                status["status"] = "warning"
                status["message"] = "No API credentials configured (degraded mode)"
            else:
                configured_apis = list(creds.keys())
                status["message"] = f"Configured: {', '.join(configured_apis)}"

        except Exception as e:
            status["status"] = "error"
            status["message"] = str(e)

        return status

    def run_all_checks(self) -> dict:
        """Run all health checks."""
        results = {
            "timestamp": datetime.now().isoformat(),
            "overall_status": "ok",
            "checks": {
                "database": self.check_database(),
                "storage": self.check_storage(),
                "environment": self.check_environment(),
                "credentials": self.check_credentials(),
            }
        }

        # Determine overall status
        statuses = [check["status"] for check in results["checks"].values()]

        if "error" in statuses:
            results["overall_status"] = "error"
        elif "warning" in statuses:
            results["overall_status"] = "warning"

        return results

    def print_report(self, results: dict = None):
        """Print health check report."""
        if results is None:
            results = self.run_all_checks()

        print("\n" + "="*60)
        print("OSINT PLATFORM - HEALTH CHECK REPORT")
        print("="*60)
        print(f"Timestamp: {results['timestamp']}")
        print(f"Overall Status: {results['overall_status'].upper()}")
        print("="*60)

        for check_name, check_result in results["checks"].items():
            status_symbol = "✅" if check_result["status"] == "ok" else "⚠️" if check_result["status"] == "warning" else "❌"
            print(f"\n{status_symbol} {check_name.upper()}: {check_result['status'].upper()}")
            print(f"   {check_result['message']}")

            if check_result.get("details"):
                for key, value in check_result["details"].items():
                    if isinstance(value, list):
                        print(f"   - {key}: {', '.join(map(str, value))}")
                    elif isinstance(value, float):
                        print(f"   - {key}: {value:.2f}")
                    else:
                        print(f"   - {key}: {value}")

        print("\n" + "="*60 + "\n")


if __name__ == "__main__":
    checker = HealthCheck()
    checker.print_report()
