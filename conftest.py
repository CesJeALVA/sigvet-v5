import os

# Las pruebas usan una base SQLite en memoria; main.py la lee de esta variable.
os.environ.setdefault("SIGVET_DB_URL", "sqlite://")

pytest_plugins = ["nicegui.testing.user_plugin"]
