class UserBase:
    """Base interface for the five user management operations."""

    def create_user(self, request: str) -> str:
        """Create from {name, display_name}; names are unique and at most 64 chars."""
        raise NotImplementedError

    def list_users(self) -> str:
        """Return the user list with name, display_name and creation_time."""
        raise NotImplementedError

    def describe_user(self, request: str) -> str:
        """Describe a user selected by {id}."""
        raise NotImplementedError

    def update_user(self, request: str) -> str:
        """Update {id, user:{name,display_name}}; name is immutable."""
        raise NotImplementedError

    def get_user_teams(self, request: str) -> str:
        """Return team name, description and creation_time for {id}."""
        raise NotImplementedError
