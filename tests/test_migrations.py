import shutil
import sqlite3
from contextlib import closing
from pathlib import Path

import pytest
from alembic import command


def test_upgrade_preserves_legacy_data(migration_config, tmp_path):
    config = migration_config
    path = tmp_path / "test.db"
    command.upgrade(config, "001")
    with closing(sqlite3.connect(path)) as db:
        db.executescript("""
            INSERT INTO users VALUES (7, 'old', 'hash');
            INSERT INTO sessions VALUES (3, 7, CURRENT_TIMESTAMP);
            INSERT INTO messages VALUES (2, 3, 'user', 'Привет', CURRENT_TIMESTAMP);
        """)
    command.upgrade(config, "head")
    command.check(config)
    with closing(sqlite3.connect(path)) as db:
        assert db.execute("PRAGMA foreign_key_check").fetchall() == []
        assert db.execute("""
            SELECT u.username, u.email, u.password_hash, m.text
            FROM users u JOIN sessions s ON s.user_id = u.id
            JOIN messages m ON m.session_id = s.id
        """).fetchall() == [("old", None, "hash", "Привет")]
    command.downgrade(config, "001")
    command.upgrade(config, "head")
    command.check(config)


def test_protect_email_accounts(migration_config, tmp_path):
    command.upgrade(migration_config, "head")
    with closing(sqlite3.connect(tmp_path / "test.db")) as db:
        db.execute("INSERT INTO users(email, password_hash) VALUES ('a@example.com', 'hash')")
        db.commit()
    with pytest.raises(RuntimeError, match="email"):
        command.downgrade(migration_config, "001")
    command.check(migration_config)


def test_generate_revision_in_copy(migration_config, tmp_path):
    config = migration_config
    source = Path(__file__).resolve().parents[1] / "migrations"
    copy = tmp_path / "migrations"
    shutil.copytree(source, copy, ignore=shutil.ignore_patterns("__pycache__"))
    config.set_main_option("script_location", str(copy))
    command.upgrade(config, "head")
    script = command.revision(config, message="test generation", autogenerate=True)
    assert Path(script.path).name == f"{script.revision}_test_generation.py"
    command.upgrade(config, "head")
