class TeamBase:
    """Base interface for team management APIs."""

    def create_team(self, request: str) -> str: raise NotImplementedError
    def list_teams(self) -> str: raise NotImplementedError
    def describe_team(self, request: str) -> str: raise NotImplementedError
    def update_team(self, request: str) -> str: raise NotImplementedError
    def add_users_to_team(self, request: str): raise NotImplementedError
    def remove_users_from_team(self, request: str): raise NotImplementedError
    def list_team_users(self, request: str): raise NotImplementedError
