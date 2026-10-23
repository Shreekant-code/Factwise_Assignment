"""Concrete team API implementation backed by local JSON files."""
from datetime import datetime, timezone
from uuid import uuid4

from team_base import TeamBase

from .helpers import ValidationError, json_result, parse_json, require_text
from .services import ConflictError, NotFoundError, UserService
from .storage import JsonStorage


class TeamService(TeamBase):
    def __init__(self, storage=None, users_storage=None):
        self.storage = storage or JsonStorage("teams.json")
        self.users = UserService(storage=users_storage)

    def _teams(self):
        teams = self.storage.read([])
        if not isinstance(teams, list) or any(not isinstance(team, dict) for team in teams):
            raise ValidationError("Stored team data is invalid")
        return teams

    @staticmethod
    def _find(teams, team_id):
        team = next((row for row in teams if row.get("id") == team_id), None)
        if team is None:
            raise NotFoundError("Team not found")
        return team

    def create_team(self, request: str) -> str:
        data = parse_json(request)
        name = require_text(data, "name", max_length=64)
        description = require_text(data, "description", max_length=128)
        admin = require_text(data, "admin")
        self.users._find(admin)
        teams = self._teams()
        if any(row.get("name", "").casefold() == name.casefold() for row in teams):
            raise ConflictError("Team name must be unique")
        team = {"id": str(uuid4()), "name": name, "description": description,
                "creation_time": datetime.now(timezone.utc).isoformat(), "admin": admin,
                "users": [admin]}
        teams.append(team)
        self.storage.write(teams)
        return json_result({"id": team["id"]})

    def list_teams(self) -> str:
        teams = sorted(self._teams(), key=lambda row: (row.get("name", "").casefold(), row.get("id", "")))
        return json_result([{key: row[key] for key in
                             ("name", "description", "creation_time", "admin")} for row in teams])

    def describe_team(self, request: str) -> str:
        team_id = require_text(parse_json(request), "id")
        team = self._find(self._teams(), team_id)
        return json_result({key: team[key] for key in
                            ("name", "description", "creation_time", "admin")})

    def update_team(self, request: str) -> str:
        data = parse_json(request)
        team_id = require_text(data, "id")
        changes = data.get("team")
        if not isinstance(changes, dict) or not changes:
            raise ValidationError("'team' must be a non-empty object")
        if set(changes) - {"name", "description", "admin"}:
            raise ValidationError("'team' contains unsupported fields")
        teams = self._teams()
        team = self._find(teams, team_id)
        updated = dict(team)
        if "name" in changes:
            name = require_text(changes, "name", max_length=64)
            if any(row["id"] != team_id and row.get("name", "").casefold() == name.casefold()
                   for row in teams):
                raise ConflictError("Team name must be unique")
            updated["name"] = name
        if "description" in changes:
            updated["description"] = require_text(changes, "description", max_length=128)
        if "admin" in changes:
            admin = require_text(changes, "admin")
            self.users._find(admin)
            updated["admin"] = admin
            if admin not in updated["users"]:
                if len(updated["users"]) >= 50:
                    raise ValidationError("A team cannot have more than 50 users")
                updated["users"].append(admin)
        teams[teams.index(team)] = updated
        self.storage.write(teams)
        return json_result({"id": team_id})

    def _change_users(self, request, *, add):
        data = parse_json(request)
        team_id = require_text(data, "id")
        user_ids = data.get("users")
        if not isinstance(user_ids, list) or any(not isinstance(item, str) or not item.strip()
                                                 for item in user_ids):
            raise ValidationError("'users' must be a list of non-empty user IDs")
        if len(user_ids) > 50:
            raise ValidationError("At most 50 users may be supplied per request")
        user_ids = list(dict.fromkeys(item.strip() for item in user_ids))
        for user_id in user_ids:
            self.users._find(user_id)
        teams = self._teams()
        team = self._find(teams, team_id)
        current = list(team.get("users", []))
        if add:
            new_users = [user_id for user_id in user_ids if user_id not in current]
            if len(current) + len(new_users) > 50:
                raise ValidationError("A team cannot have more than 50 users")
            current.extend(new_users)
        else:
            current = [user_id for user_id in current if user_id not in user_ids]
            if team.get("admin") not in current:
                raise ValidationError("The team admin must remain a team member")
        team["users"] = current
        self.storage.write(teams)
        return json_result({"id": team_id, "users": current})

    def add_users_to_team(self, request: str):
        return self._change_users(request, add=True)

    def remove_users_from_team(self, request: str):
        return self._change_users(request, add=False)

    def list_team_users(self, request: str):
        team_id = require_text(parse_json(request), "id")
        team = self._find(self._teams(), team_id)
        all_users = self.users._users()
        by_id = {user.get("id"): user for user in all_users}
        members = []
        for user_id in team.get("users", []):
            user = by_id.get(user_id)
            if user is None:
                continue
            members.append({"id": user_id, "name": user["name"],
                            "display_name": user["display_name"]})
        members.sort(key=lambda user: (user["name"].casefold(), user["id"]))
        return json_result(members)
