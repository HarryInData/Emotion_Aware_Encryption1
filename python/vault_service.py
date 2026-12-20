"""Handle UI events locally. Only the Python scanner can authorize a match."""
import os

import cv2

from db_manager import DatabaseManager, EXPRESSIONS, StorageError
from vision import FRAMES, ScanError


def view_data():
    data = {"records": [], "frames": FRAMES, "expressions": EXPRESSIONS,
            "backend": "MySQL" if os.getenv("VAULT_BACKEND") == "mysql" else "SQLite"}
    try:
        data["records"] = [{"id": i, "name": name, "role": role}
                           for i, name, role in DatabaseManager().files()]
    except StorageError as error:
        data["storageError"] = str(error)
    return data


def handle(event, scanner):
    if not isinstance(event, dict) or not isinstance(event.get("id"), str):
        return {}
    reply = {"id": event["id"]}
    action = event.get("action")
    try:
        if action == "refresh":
            return reply
        if action == "save":
            name, message, role = event.get("name"), event.get("message"), event.get("role")
            if (not isinstance(name, str) or len(name) > 120 or not isinstance(message, str)
                    or len(message) > 10000 or type(role) is not int or role not in EXPRESSIONS):
                raise ValueError("Check the title, record length and expression.")
            number, key = DatabaseManager().save(name, message, role)
            return dict(reply, number=number, key=key)
        if action not in ("practice", "unlock"):
            raise ValueError("Unknown action.")
        if action == "unlock":
            key, number = event.get("key"), event.get("number")
            if not isinstance(key, str) or not 1 <= len(key) <= 100 or type(number) is not int:
                raise ValueError("Select a record and enter its key.")
        report = scanner().scan(event.get("frames"))
        reply["scan"] = {"label": report.label, "stable": report.stable,
                         "votes": report.votes, "scores": report.scores}
        if action == "unlock":
            if not report.stable:
                raise ScanError("The expression was unclear. Hold steady and try again.")
            reply["message"] = DatabaseManager().unlock(number, key, report)
    except (StorageError, ValueError, PermissionError) as error:
        reply["error"] = str(error)
    except (OSError, cv2.error):
        reply["error"] = "The scanner could not load. Check the model files and retry."
    return reply
