import json

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

from .helpers import ValidationError
from .services import ConflictError, NotFoundError, UserService
from .team_services import TeamService
from .board_services import ProjectBoardService


def _response(request, action):
    try:
        result = action()
        return JsonResponse(json.loads(result), safe=False,
                            status=201 if request.method == "POST" else 200)
    except NotFoundError as exc:
        return JsonResponse({"error": str(exc)}, status=404)
    except ConflictError as exc:
        return JsonResponse({"error": str(exc)}, status=409)
    except (ValidationError, json.JSONDecodeError, UnicodeDecodeError, TypeError, KeyError) as exc:
        return JsonResponse({"error": str(exc)}, status=400)


@csrf_exempt
def users_endpoint(request, user_id=None, action=None):
    service = UserService()
    try:
        if request.method == "GET":
            if action == "teams" and user_id:
                result = service.get_user_teams(json.dumps({"id": user_id}))
            elif user_id:
                result = service.describe_user(json.dumps({"id": user_id}))
            else:
                result = service.list_users()
        elif request.method == "POST" and not user_id:
            result = service.create_user(request.body.decode("utf-8"))
        elif request.method == "PUT" and user_id:
            data = json.loads(request.body or b"{}")
            data["id"] = user_id
            result = service.update_user(data)
        else:
            return JsonResponse({"error": "Method not allowed"}, status=405)
        return JsonResponse(json.loads(result), safe=False, status=201 if request.method == "POST" else 200)
    except NotFoundError as exc:
        return JsonResponse({"error": str(exc)}, status=404)
    except ConflictError as exc:
        return JsonResponse({"error": str(exc)}, status=409)
    except (ValidationError, json.JSONDecodeError, UnicodeDecodeError, TypeError) as exc:
        return JsonResponse({"error": str(exc)}, status=400)


@csrf_exempt
def teams_endpoint(request, team_id=None, action=None):
    service = TeamService()
    body = lambda: request.body.decode("utf-8")
    if request.method == "GET":
        if action == "users":
            return _response(request, lambda: service.list_team_users(json.dumps({"id": team_id})))
        if team_id:
            return _response(request, lambda: service.describe_team(json.dumps({"id": team_id})))
        return _response(request, service.list_teams)
    if request.method == "POST" and action == "users":
        def add_members():
            data = json.loads(body() or "{}")
            data["id"] = team_id
            return service.add_users_to_team(data)
        return _response(request, add_members)
    if request.method == "DELETE" and action == "users":
        def remove_members():
            data = json.loads(body() or "{}")
            data["id"] = team_id
            return service.remove_users_from_team(data)
        return _response(request, remove_members)
    if request.method == "POST" and team_id is None:
        return _response(request, lambda: service.create_team(body()))
    if request.method == "PUT" and team_id:
        def update_team():
            data = json.loads(body() or "{}")
            data["id"] = team_id
            return service.update_team(data)
        return _response(request, update_team)
    return JsonResponse({"error": "Method not allowed"}, status=405)


@csrf_exempt
def boards_endpoint(request, team_id=None, board_id=None, task_id=None, action=None):
    service = ProjectBoardService()
    body = lambda: request.body.decode("utf-8")
    if action == "list" and request.method == "GET":
        return _response(request, lambda: service.list_boards(json.dumps({"id": team_id})))
    if action == "close" and request.method == "POST":
        return _response(request, lambda: service.close_board(json.dumps({"id": board_id})))
    if action == "export" and request.method == "POST":
        return _response(request, lambda: service.export_board(json.dumps({"id": board_id})))
    if action == "tasks" and request.method == "POST":
        def add_task():
            data = json.loads(body() or "{}")
            data["board_id"] = board_id
            return service.add_task(data)
        return _response(request, add_task)
    if action == "status" and request.method == "PUT":
        def update_status():
            data = json.loads(body() or "{}")
            data["id"] = task_id
            return service.update_task_status(data)
        return _response(request, update_status)
    if request.method == "POST" and board_id is None:
        return _response(request, lambda: service.create_board(body()))
    return JsonResponse({"error": "Method not allowed"}, status=405)
