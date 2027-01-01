"""Single-user SQLite vault with opt-in support for the existing MySQL schema."""
import os
import sqlite3
from contextlib import closing
from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken

# Preserve the original table's integer values. Never substitute a default on read.
EXPRESSIONS = {1: "happy", 2: "neutral", 3: "sad", 4: "angry", 5: "surprise"}


class StorageError(Exception):
    pass


class DatabaseManager:
    def __init__(self):
        backend = os.getenv("VAULT_BACKEND", "sqlite")
        if backend == "sqlite":
            path = Path(os.environ.get("VAULT_DB", Path.home() / ".opticrypt" / "vault.sqlite3"))
            try:
                path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            except OSError as error:
                raise StorageError("Choose a writable directory with VAULT_DB.") from error
            self.connect = lambda: sqlite3.connect(path, timeout=10)
            self.errors = (sqlite3.Error,)
            self.placeholder = "?"
            self._query("""CREATE TABLE IF NOT EXISTS encrypted_files (
                        file_id INTEGER PRIMARY KEY, filename TEXT NOT NULL,
                        ciphertext TEXT NOT NULL, required_role_id INTEGER NOT NULL)""")
        elif backend == "mysql":
            try:
                import mysql.connector
                config = dict(host=os.getenv("MYSQL_HOST", "localhost"),
                              database=os.getenv("MYSQL_DATABASE", "opticrypt_db"),
                              user=os.environ["MYSQL_USER"], password=os.environ["MYSQL_PASSWORD"])
            except (ImportError, KeyError) as error:
                raise StorageError("Install mysql-connector-python and set MYSQL_USER and MYSQL_PASSWORD.") from error
            self.connect = lambda: mysql.connector.connect(**config, connection_timeout=5)
            self.errors = (mysql.connector.Error,)
            self.placeholder = "%s"
        else:
            raise StorageError("Use sqlite or mysql for VAULT_BACKEND.")

    def _query(self, sql, args=(), *, read=False):
        try:
            with closing(self.connect()) as conn, closing(conn.cursor()) as cursor:
                cursor.execute(sql.replace("?", self.placeholder), args)
                if read:
                    return cursor.fetchall()
                conn.commit()
                return cursor.lastrowid
        except self.errors as error:
            raise StorageError("Vault unavailable. Check database access, schema and storage space.") from error

    def save(self, name, message, role):
        # Keep this boundary safe for direct callers as well as the validated UI event handler.
        if (not isinstance(name, str) or not isinstance(message, str) or type(role) is not int
                or role not in EXPRESSIONS or not name.strip() or not message.strip()):
            raise ValueError("Choose a valid name, message and expression.")
        key = Fernet.generate_key()
        token = Fernet(key).encrypt(message.encode()).decode()
        file_id = self._query("""INSERT INTO encrypted_files (filename, ciphertext, required_role_id)
                               VALUES (?, ?, ?)""", (name.strip(), token, role))
        return file_id, key.decode()

    def files(self):
        return self._query("""SELECT file_id, filename, required_role_id
                            FROM encrypted_files ORDER BY file_id DESC""", read=True)

    def unlock(self, file_id, key, report):
        # Validate direct callers before touching storage or invoking Fernet.
        if not isinstance(key, str) or not key.strip() or len(key) > 100:
            raise ValueError("Enter a valid saved key.")
        if not callable(getattr(report, "matches", None)):
            raise ValueError("Complete an expression scan before unlocking.")
        rows = self._query("SELECT ciphertext, required_role_id FROM encrypted_files WHERE file_id = ?",
                           (file_id,), read=True)
        if not rows:
            raise StorageError("This message no longer exists.")
        token, role = rows[0]
        if role not in EXPRESSIONS or not report.matches(EXPRESSIONS[role]):
            raise PermissionError("The expression check did not pass.")
        try:
            return Fernet(key.strip().encode()).decrypt(token).decode()
        except (InvalidToken, ValueError, TypeError) as error:
            raise ValueError("Incorrect key or damaged message. Check your saved key.") from error
