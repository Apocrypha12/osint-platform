"""Session pool for managing separate burner sessions for restricted targets."""


class SessionPool:
    """Keeps the restricted-target session isolated from the normal polling seat.

    This prevents a single restricted account's IP flag from taking down
    the entire polling operation.
    """

    def __init__(self, default_session_file: str, restricted_session_file: str | None = None):
        """Initialize session pool.

        Args:
            default_session_file: Path to the default burner session file
            restricted_session_file: Path to the restricted burner session file
                                     Falls back to default if None
        """
        self.default = default_session_file
        self.restricted = restricted_session_file or default_session_file

    def for_target(self, target: dict) -> str:
        """Get the session file path for a target.

        Args:
            target: Target dict with optional 'status' key

        Returns:
            Path to the session file to use
        """
        if target.get("status") == "restricted":
            return self.restricted
        return self.default
