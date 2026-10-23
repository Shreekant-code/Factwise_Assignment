"""Concrete project board and task APIs backed by JSON files."""
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from project_board_base import ProjectBoardBase

from .helpers import ValidationError, json_result, parse_json, require_text
from .services import ConflictError, NotFoundError, UserService
from .storage import JsonStorage
from .team_services import TeamService


class ProjectBoardService(ProjectBoardBase):
    STATUSES = {"OPEN", "IN_PROGRESS", "COMPLETE"}

    def __init__(self, storage=None, teams_storage=None, users_storage=None, out_dir=None):
        self.storage = storage or JsonStorage("boards.json")
        self.teams = TeamService(storage=teams_storage, users_storage=users_storage)
        self.users = UserService(storage=users_storage)
        self.out_dir = Path(out_dir) if out_dir else Path(__file__).resolve().parent.parent / "out"

    def _boards(self):
        boards = self.storage.read([])
        if not isinstance(boards, list) or any(not isinstance(board, dict) for board in boards):
            raise ValidationError("Stored board data is invalid")
        return boards

    @staticmethod
    def _find_board(boards, board_id):
        board = next((row for row in boards if row.get("id") == board_id), None)
        if board is None:
            raise NotFoundError("Board not found")
        return board

    @staticmethod
    def _time(data, field):
        value = data.get(field)
        if value is None:
            return datetime.now(timezone.utc).isoformat()
        if not isinstance(value, str) or not value.strip():
            raise ValidationError(f"'{field}' must be an ISO date-time string")
        try:
            datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
        except ValueError as exc:
            raise ValidationError(f"'{field}' must be an ISO date-time string") from exc
        return value.strip()

    def create_board(self, request: str):
        data = parse_json(request)
        name = require_text(data, "name", max_length=64)
        description = require_text(data, "description", max_length=128)
        team_id = require_text(data, "team_id")
        self.teams._find(self.teams._teams(), team_id)
        boards = self._boards()
        if any(board.get("team_id") == team_id and board.get("name", "").casefold() == name.casefold()
               for board in boards):
            raise ConflictError("Board name must be unique within its team")
        board = {"id": str(uuid4()), "name": name, "description": description,
                 "team_id": team_id, "creation_time": self._time(data, "creation_time"),
                 "status": "OPEN", "tasks": []}
        boards.append(board)
        self.storage.write(boards)
        return json_result({"id": board["id"]})

    def close_board(self, request: str) -> str:
        board_id = require_text(parse_json(request), "id")
        boards = self._boards()
        board = self._find_board(boards, board_id)
        if board.get("status") == "CLOSED":
            raise ValidationError("Board is already closed")
        if any(task.get("status") != "COMPLETE" for task in board.get("tasks", [])):
            raise ValidationError("A board can close only after every task is complete")
        board["status"] = "CLOSED"
        board["end_time"] = datetime.now(timezone.utc).isoformat()
        self.storage.write(boards)
        return json_result({"id": board_id, "status": "CLOSED", "end_time": board["end_time"]})

    def add_task(self, request: str) -> str:
        data = parse_json(request)
        board_id = require_text(data, "board_id")
        title = require_text(data, "title", max_length=64)
        description = require_text(data, "description", max_length=128)
        user_id = require_text(data, "user_id")
        boards = self._boards()
        board = self._find_board(boards, board_id)
        if board.get("status") != "OPEN":
            raise ValidationError("Tasks can be added only to an OPEN board")
        if any(task.get("title", "").casefold() == title.casefold() for task in board.get("tasks", [])):
            raise ConflictError("Task title must be unique within its board")
        self.users._find(user_id)
        team = self.teams._find(self.teams._teams(), board["team_id"])
        if user_id not in team.get("users", []):
            raise ValidationError("Task assignee must belong to the board's team")
        task = {"id": str(uuid4()), "title": title, "description": description,
                "user_id": user_id, "creation_time": self._time(data, "creation_time"),
                "status": "OPEN"}
        board.setdefault("tasks", []).append(task)
        self.storage.write(boards)
        return json_result({"id": task["id"]})

    def update_task_status(self, request: str):
        data = parse_json(request)
        task_id = require_text(data, "id")
        status = data.get("status")
        if not isinstance(status, str) or status not in self.STATUSES:
            raise ValidationError("'status' must be OPEN, IN_PROGRESS, or COMPLETE")
        boards = self._boards()
        for board in boards:
            for task in board.get("tasks", []):
                if task.get("id") == task_id:
                    if board.get("status") != "OPEN":
                        raise ValidationError("Tasks on a closed board cannot be changed")
                    task["status"] = status
                    self.storage.write(boards)
                    return json_result({"id": task_id, "status": status})
        raise NotFoundError("Task not found")

    def list_boards(self, request: str) -> str:
        team_id = require_text(parse_json(request), "id")
        self.teams._find(self.teams._teams(), team_id)
        boards = [board for board in self._boards()
                  if board.get("team_id") == team_id and board.get("status") == "OPEN"]
        boards.sort(key=lambda board: (board.get("name", "").casefold(), board.get("id", "")))
        return json_result([{"id": board["id"], "name": board["name"]} for board in boards])

    def export_board(self, request: str) -> str:
        board_id = require_text(parse_json(request), "id")
        board = self._find_board(self._boards(), board_id)
        team = self.teams._find(self.teams._teams(), board["team_id"])
        tasks = sorted(board.get("tasks", []), key=lambda task: task.get("title", "").casefold())
        lines = [f"PROJECT BOARD: {board['name']}", "=" * (15 + len(board["name"])),
                 f"Team: {team['name']}", f"Description: {board['description']}",
                 f"Status: {board['status']}", f"Created: {board['creation_time']}"]
        if board.get("end_time"):
            lines.append(f"Closed: {board['end_time']}")
        lines.extend(["", "TASKS", "-----"])
        if not tasks:
            lines.append("No tasks")
        for task in tasks:
            user = next((row for row in self.users._users() if row.get("id") == task["user_id"]), {})
            lines.extend([f"[{task['status']}] {task['title']}",
                          f"  Assigned to: {user.get('display_name', user.get('name', 'Unknown user'))}",
                          f"  Created: {task['creation_time']}", f"  {task['description']}", ""])
        self.out_dir.mkdir(parents=True, exist_ok=True)
        filename = f"board_{board_id}.txt"
        target = self.out_dir / filename
        target.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
        return json_result({"out_file": filename})
