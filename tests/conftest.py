"""Points the app at temp SQLite files before any test module imports `api`/`app`.

pytest_configure runs before test collection/imports, so setting the env vars here
(rather than in a fixture) guarantees `api.__init__`'s `Settings()` — which reads env
vars at import time — picks up the temp paths instead of the real `.env` defaults.
"""

import os
import tempfile


def pytest_configure(config):
    tmp_dir = tempfile.mkdtemp(prefix="orchestrator_intermediate_test_")
    os.environ["SQLITE_PATH"] = os.path.join(tmp_dir, "app.sqlite3")
    os.environ["CHECKPOINT_DB_PATH"] = os.path.join(tmp_dir, "checkpoints.sqlite3")
    os.environ["JWT_SECRET"] = "test-secret-do-not-use-in-prod"
    os.environ["API_KEY"] = ""
