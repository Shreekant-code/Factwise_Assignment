import json
import tempfile
import unittest
from pathlib import Path

from planner.helpers import ValidationError, json_result, parse_json, require_text
from planner.storage import JsonStorage, StorageError


class StorageTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.storage = JsonStorage("sample.json", self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def test_missing_returns_default_and_write_read_round_trip(self):
        self.assertEqual(self.storage.read([]), [])
        value = {"unicode": "नमस्ते", "items": [1, 2]}
        self.storage.write(value)
        self.assertEqual(self.storage.read(), value)

    def test_delete_and_corrupt_json(self):
        self.storage.write({"ok": True})
        self.storage.delete()
        self.assertIsNone(self.storage.read())
        self.storage.path.parent.mkdir(parents=True, exist_ok=True)
        self.storage.path.write_text("{", encoding="utf-8")
        with self.assertRaises(StorageError):
            self.storage.read()

    def test_rejects_path_traversal(self):
        with self.assertRaises(ValueError):
            JsonStorage("../outside.json", self.temp.name)


class HelperTests(unittest.TestCase):
    def test_parse_json_object_or_string(self):
        self.assertEqual(parse_json('{"a":1}'), {"a": 1})
        self.assertEqual(parse_json({"a": 1}), {"a": 1})
        for invalid in ("{", "[]", 3):
            with self.subTest(invalid=invalid), self.assertRaises(ValidationError):
                parse_json(invalid)

    def test_required_text_and_json_serialization(self):
        self.assertEqual(require_text({"name": "  Ada "}, "name"), "Ada")
        with self.assertRaises(ValidationError):
            require_text({"name": " "}, "name")
        self.assertEqual(json.loads(json_result({"x": "✓"})), {"x": "✓"})


if __name__ == "__main__":
    unittest.main()
