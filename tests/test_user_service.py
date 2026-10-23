import json
import tempfile
import unittest

from planner.services import ConflictError, NotFoundError, UserService
from planner.storage import JsonStorage


class UserServiceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.service = UserService(
            JsonStorage("users.json", self.temp.name),
            JsonStorage("teams.json", self.temp.name),
        )

    def tearDown(self):
        self.temp.cleanup()

    def create(self, name="ada", display_name="Ada Lovelace"):
        return json.loads(self.service.create_user(json.dumps({"name": name, "display_name": display_name})))['id']

    def test_create_list_describe_and_update(self):
        user_id = self.create()
        listed = json.loads(self.service.list_users())
        self.assertEqual(listed[0]["name"], "ada")
        self.assertIn("creation_time", listed[0])
        description = json.loads(self.service.describe_user(json.dumps({"id": user_id})))
        self.assertEqual(description["description"], "Ada Lovelace")
        self.assertEqual(json.loads(self.service.update_user(json.dumps({
            "id": user_id, "user": {"display_name": "Countess"}
        })),), {"id": user_id})
        updated_description = json.loads(self.service.describe_user(json.dumps({"id": user_id})))
        self.assertEqual(updated_description["description"], "Countess")

    def test_unique_names_and_constraints(self):
        self.create()
        with self.assertRaises(ConflictError):
            self.create("ADA", "Second")
        with self.assertRaises(ValueError):
            self.service.create_user(json.dumps({"name": "n" * 65, "display_name": "Name"}))
        with self.assertRaises(ValueError):
            self.service.update_user(json.dumps({"id": "id", "user": {"name": "new"}}))

    def test_get_user_teams_and_missing_user(self):
        user_id = self.create()
        self.service.teams_storage.write([{
            "id": "t1", "name": "Platform", "description": "Build", "creation_time": "now", "users": [user_id]
        }])
        teams = json.loads(self.service.get_user_teams(json.dumps({"id": user_id})))
        self.assertEqual(teams[0]["name"], "Platform")
        with self.assertRaises(NotFoundError):
            self.service.describe_user(json.dumps({"id": "missing"}))


if __name__ == "__main__":
    unittest.main()
