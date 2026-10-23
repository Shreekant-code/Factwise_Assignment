"""Concrete user service implementing the supplied UserBase contract."""
from datetime import datetime, timezone
from uuid import uuid4

from user_base import UserBase

from .helpers import ValidationError, json_result, parse_json, require_text
from .storage import JsonStorage


class NotFoundError(LookupError):
    """An identifier does not refer to a persisted record."""


class ConflictError(ValueError):
    """A unique user name is already in use."""


class UserService(UserBase):
    """User operations expose JSON strings and persist records in db/users.json."""

    def __init__(self, storage=None, teams_storage=None):
        self.storage = storage or JsonStorage("users.json")
        self.teams_storage = teams_storage or JsonStorage("teams.json")

    def _users(self):
        users = self.storage.read([])
        if not isinstance(users, list) or any(not isinstance(user, dict) for user in users):
            raise ValidationError("Stored user data is invalid")
        return users

    def _find(self, user_id, users=None):
        user = next((item for item in (users if users is not None else self._users())
                     if item.get("id") == user_id), None)
        if user is None:
            raise NotFoundError("User not found")
        return user

    @staticmethod
    def _display_name(data, *, max_length=64):
        return require_text(data, "display_name", max_length=max_length)

    def create_user(self, request: str) -> str:
        data = parse_json(request)
        name = require_text(data, "name", max_length=64)
        display_name = self._display_name(data)
        users = self._users()
        if any(user.get("name", "").casefold() == name.casefold() for user in users):
            raise ConflictError("User name must be unique")
        user = {
            "id": str(uuid4()),
            "name": name,
            "display_name": display_name,
            "creation_time": datetime.now(timezone.utc).isoformat(),
        }
        users.append(user)
        self.storage.write(users)
        return json_result({"id": user["id"]})

    def list_users(self) -> str:
        users = self._users()
        users.sort(key=lambda user: (user.get("name", "").casefold(), user.get("id", "")))
        return json_result([
            {key: user[key] for key in ("name", "display_name", "creation_time")}
            for user in users
        ])

    def describe_user(self, request: str) -> str:
        data = parse_json(request)
        user_id = require_text(data, "id")
        user = self._find(user_id)
        # The supplied interface asks for `description`, while creation only
        # accepts `display_name`; map the display name to that description.
        return json_result({
            "name": user["name"],
            "description": user["display_name"],
            "creation_time": user["creation_time"],
        })

    def update_user(self, request: str) -> str:
        data = parse_json(request)
        user_id = require_text(data, "id")
        changes = data.get("user")
        if not isinstance(changes, dict):
            raise ValidationError("'user' must be an object")
        if "name" in changes:
            raise ValidationError("User name cannot be updated")
        if not changes or set(changes) - {"display_name"}:
            raise ValidationError("'user' must contain display_name only")
        display_name = self._display_name(changes, max_length=128)
        users = self._users()
        user = self._find(user_id, users)
        user["display_name"] = display_name
        self.storage.write(users)
        return json_result({"id": user_id})

    def get_user_teams(self, request: str) -> str:
        data = parse_json(request)
        user_id = require_text(data, "id")
        self._find(user_id)
        teams = self.teams_storage.read([])
        if not isinstance(teams, list) or any(not isinstance(team, dict) for team in teams):
            raise ValidationError("Stored team data is invalid")
        memberships = [team for team in teams if user_id in team.get("users", [])]
        memberships.sort(key=lambda team: team.get("name", "").casefold())
        return json_result([
            {key: team.get(key, "") for key in ("name", "description", "creation_time")}
            for team in memberships
        ])
