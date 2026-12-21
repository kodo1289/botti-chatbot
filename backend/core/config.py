import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy.engine import make_url

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")


def database_url():
    url = make_url(os.getenv("DATABASE_URL", "sqlite+aiosqlite:///data/botti.db"))
    if url.get_backend_name() != "sqlite" or not url.database:
        raise ValueError("DATABASE_URL должен указывать на SQLite")
    if url.database != ":memory:":
        path = ROOT / url.database
        path.parent.mkdir(parents=True, exist_ok=True)
        url = url.set(database=str(path))
    return url.set(drivername="sqlite+aiosqlite")
