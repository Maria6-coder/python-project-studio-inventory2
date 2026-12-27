"""JSON persistence and generic record operations."""
import json
import os
from datetime import datetime
from pathlib import Path
from models.entities import SCHEMA


class Database:
    def __init__(self, folder="data"):
        self.folder = Path(folder)
        self.folder.mkdir(exist_ok=True)
        self.tables = {name: self._load(name) for name in SCHEMA}

    def _load(self, name):
        path = self.folder / f"{name}.json"
        if not path.exists():
            path.write_text("[]", encoding="utf-8")
        try:
            rows = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(rows, list):
                raise ValueError("expected a list")
            return rows
        except ValueError as error:
            # Stop instead of overwriting the user's data with an empty list.
            raise SystemExit(f"Corrupted file {path}: {error}. Fix or restore it.")

    def save(self):
        for name, rows in self.tables.items():
            temp = self.folder / f"{name}.tmp"
            temp.write_text(json.dumps(rows, indent=2), encoding="utf-8")
            os.replace(temp, self.folder / f"{name}.json")

    def all(self, table):
        return self.tables[table]

    def get(self, table, record_id):
        key = SCHEMA[table][0]
        for row in self.tables[table]:
            if row[key] == record_id:
                return row
        raise ValueError(f"{key} {record_id} not found")

    def where(self, table, **match):
        return [r for r in self.tables[table] if all(r[k] == v for k, v in match.items())]

    def insert(self, table, **values):
        key = SCHEMA[table][0]
        new_id = max((r[key] for r in self.tables[table]), default=0) + 1
        row = {key: new_id, **values}
        self.tables[table].append(row)
        return row


def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M")
