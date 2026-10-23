# Team Project Planner

A Django-based JSON API for managing users, teams, project boards and tasks, backed by local JSON files in `db/`. Run with `python manage.py runserver`. Install dependencies with `pip install -r requirements.txt`.

The attached assignment provides `UserBase`, whose five methods are implemented by `planner.services.UserService`: create, list, describe, update, and get user teams. Service methods accept and return JSON strings. User names are unique case-insensitively; UUIDs identify records, and creation times use UTC ISO 8601. The interface has one mismatch: user creation accepts `display_name`, while `describe_user` asks for `description`; the implementation returns the display name as the description. The assignment says updates return no defined payload, so `update_user` returns the updated user's ID as JSON. Validation, conflict, and not-found errors are raised by the service and mapped to HTTP responses by the Django view.

The persistence layer uses a single JSON document per resource because the assignment requires local file storage and the data model is small. Writes use a temporary file and atomic replacement to reduce the risk of corrupting persisted data. Runtime data is stored under `db/`; the folder is created on first write and should not be included in the submission archive.

The API routes are:

- Users: `GET/POST /api/users/`, `GET/PUT /api/users/<id>/`, `GET /api/users/<id>/teams/`
- Teams: `GET/POST /api/teams/`, `GET/PUT /api/teams/<id>/`, `GET/POST/DELETE /api/teams/<id>/users/`
- Boards: `POST /api/boards/`, `GET /api/teams/<id>/boards/`, `POST /api/boards/<id>/close/`, `POST /api/boards/<id>/tasks/`, `POST /api/boards/<id>/export/`
- Tasks: `PUT /api/tasks/<id>/status/`

Assumptions for gaps in the supplied method contracts: the team admin is initially a team member and cannot be removed while still admin; `add_task` obtains its required board ID from the containing board route (direct service calls use `board_id`); omitted board/task creation times default to current UTC while supplied times must be ISO date-times; and changes without a documented response return the affected IDs and updated membership/status as JSON. Board task assignees must be users in that board's team. Team records store member IDs so both team listing and `get_user_teams` can use the same data. The storage layer writes atomically to reduce the risk of partial JSON files. Run tests with `python -m unittest discover -s tests`.
