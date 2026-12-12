import os

# Settings() is built at import time and requires a database URL; tests never connect.
os.environ.setdefault(
    "DATABASE_URL", "postgresql+asyncpg://test:test@localhost:5432/test"
)
