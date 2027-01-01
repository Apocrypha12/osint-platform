"""Manage user credits and usage metering."""
import re
import sqlite3

from db import utcnow_iso

SIGNUP_CREDITS = 100

# Free tools are not listed: they cost nothing.
CREDIT_COSTS = {
    "insights:generate": 5,
    "insights:refresh": 5,
    "sentiment:analyze": 2,
}

def get_credit_costs() -> dict:
    return CREDIT_COSTS

def sign_in(db, email: str) -> dict:
    """Return the local user with this email, creating it on first use."""
    email = email.strip().lower()
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise ValueError("Enter a valid email address.")
    user = db.execute("SELECT id FROM users WHERE email = ?", [email]).fetchone()
    return {"id": user["id"] if user else create_user(db, email), "email": email}

def create_user(db, email: str, name: str = None) -> int:
    """Create a new user with initial credits."""
    now = utcnow_iso()
    with db:
        user_id = db.execute(
            "INSERT INTO users (email, name, created_at) VALUES (?, ?, ?)", [email, name, now]
        ).lastrowid
        db.execute(
            "INSERT INTO user_credits (user_id, credits_balance, updated_at) VALUES (?, ?, ?)",
            [user_id, SIGNUP_CREDITS, now]
        )
    return user_id

def get_user_credits(db, user_id: int) -> int:
    """Get user's current credit balance."""
    result = db.execute("SELECT credits_balance FROM user_credits WHERE user_id = ?", [user_id]).fetchone()
    if not result:
        raise ValueError("LOGIN_REQUIRED")
    return result[0]

def _record(db, user_id: int, action: str, credits_used: int, charge_id: str = None) -> None:
    """Log a transaction and change the balance. Negative credits_used adds credits."""
    now = utcnow_iso()
    db.execute(
        """
        INSERT INTO credit_transactions
        (user_id, action_type, credits_used, stripe_charge_id, created_at)
        VALUES (?, ?, ?, ?, ?)
        """,
        [user_id, action, credits_used, charge_id, now]
    )
    changed = db.execute(
        """
        UPDATE user_credits SET credits_balance = credits_balance - ?, updated_at = ?
        WHERE user_id = ? AND credits_balance >= ?
        """,
        [credits_used, now, user_id, credits_used]
    ).rowcount
    if not changed:
        raise ValueError("INSUFFICIENT_CREDITS")

def deduct_credits(db, user_id: int, action: str) -> int:
    """Charge for an action and return its cost."""
    get_user_credits(db, user_id)
    cost = CREDIT_COSTS[action]
    with db:
        _record(db, user_id, action, cost)
    return cost

def refund_credits(db, user_id: int, amount: int, action: str) -> dict:
    """Reverse a spend when an operation fails."""
    with db:
        _record(db, user_id, f"refund:{action}", -amount)
    return {"refunded": amount, "action": action}

def get_credit_packages() -> dict:
    """Get available credit purchase packages. Prices are in US dollars."""
    return {
        "starter": {"credits": 50, "price": 4.99},
        "boost": {"credits": 150, "price": 12.99},
        "pro": {"credits": 500, "price": 39.99},
    }

def grant_purchase(db, user_id: int, package_id: str, stripe_session_id: str) -> dict:
    """Add the bought credits. Stripe may send the same notice twice, so each session counts once."""
    package = get_credit_packages().get(package_id)
    if not package:
        raise ValueError(f"unknown package {package_id}")
    if db.execute("SELECT 1 FROM credit_transactions WHERE stripe_charge_id = ?", [stripe_session_id]).fetchone():
        return {"granted": 0, "duplicate": True}
    try:
        with db:
            _record(db, user_id, f"purchase_{package_id}", -package["credits"], stripe_session_id)
    except sqlite3.IntegrityError as error:
        if "stripe_charge_id" not in str(error):
            raise
        return {"granted": 0, "duplicate": True}
    return {"granted": package["credits"], "duplicate": False}

def get_transaction_history(db, user_id: int, limit: int = 50) -> list:
    """Get user's transaction history."""
    results = db.execute(
        """
        SELECT action_type, credits_used, created_at
        FROM credit_transactions
        WHERE user_id = ?
        ORDER BY id DESC
        LIMIT ?
        """,
        [user_id, limit]
    ).fetchall()
    return [
        {"action": r["action_type"], "credits_used": r["credits_used"], "created_at": r["created_at"]}
        for r in results
    ]
