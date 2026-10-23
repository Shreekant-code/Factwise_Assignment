"""Small JSON-file persistence layer. All persisted application data lives in db/."""
import json
import os
import tempfile
from pathlib import Path
from threading import RLock


DATA_DIR = Path(__file__).resolve().parent.parent / "db"
_LOCK = RLock()


class StorageError(Exception):
    """Raised when persisted data cannot be read or written safely."""


class JsonStorage:
    def __init__(self, filename, data_dir=None):
        name = str(filename)
        if not name or Path(name).name != name:
            raise ValueError("filename must be a simple file name")
        self.path = Path(data_dir or DATA_DIR) / name

    def read(self, default=None):
        with _LOCK:
            if not self.path.exists():
                return default
            try:
                with self.path.open("r", encoding="utf-8") as stream:
                    return json.load(stream)
            except (OSError, json.JSONDecodeError) as exc:
                raise StorageError(f"Unable to read {self.path.name}") from exc

    def write(self, value):
        """Atomically replace the JSON document to avoid partial writes."""
        with _LOCK:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            temp_path = None
            try:
                with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=self.path.parent,
                                                 delete=False, suffix=".tmp") as stream:
                    temp_path = Path(stream.name)
                    json.dump(value, stream, ensure_ascii=False, indent=2)
                    stream.flush()
                    os.fsync(stream.fileno())
                os.replace(temp_path, self.path)
            except (OSError, TypeError, ValueError) as exc:
                if temp_path and temp_path.exists():
                    temp_path.unlink(missing_ok=True)
                raise StorageError(f"Unable to write {self.path.name}") from exc

    def delete(self):
        with _LOCK:
            try:
                self.path.unlink(missing_ok=True)
            except OSError as exc:
                raise StorageError(f"Unable to delete {self.path.name}") from exc
