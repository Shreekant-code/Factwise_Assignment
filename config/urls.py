from django.urls import path
from planner.views import boards_endpoint, teams_endpoint, users_endpoint

urlpatterns = [
    path("api/users/", users_endpoint, name="users"),
    path("api/users/<str:user_id>/", users_endpoint, name="user"),
    path("api/users/<str:user_id>/teams/", users_endpoint, {"action": "teams"}, name="user-teams"),
    path("api/teams/", teams_endpoint, name="teams"),
    path("api/teams/<str:team_id>/", teams_endpoint, name="team"),
    path("api/teams/<str:team_id>/users/", teams_endpoint, {"action": "users"}, name="team-users"),
    path("api/teams/<str:team_id>/boards/", boards_endpoint, {"action": "list"}, name="team-boards"),
    path("api/boards/", boards_endpoint, name="boards"),
    path("api/boards/<str:board_id>/close/", boards_endpoint, {"action": "close"}, name="close-board"),
    path("api/boards/<str:board_id>/tasks/", boards_endpoint, {"action": "tasks"}, name="board-tasks"),
    path("api/boards/<str:board_id>/export/", boards_endpoint, {"action": "export"}, name="export-board"),
    path("api/tasks/<str:task_id>/status/", boards_endpoint, {"action": "status"}, name="task-status"),
]
