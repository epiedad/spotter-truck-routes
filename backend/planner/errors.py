class PlanError(Exception):
    """A planning failure the UI can show as-is."""

    def __init__(self, message: str, status: int = 400) -> None:
        super().__init__(message)
        self.status = status
