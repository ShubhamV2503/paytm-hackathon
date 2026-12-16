"""Pytest fixtures providing an isolated synthetic SQLite database."""

from __future__ import annotations

import shutil
from pathlib import Path
import pytest

from backend.data.database import DatabaseManager
from backend.data.generator import seed_database
from backend.experiments.manager import seed_initial_experiment


@pytest.fixture(scope="session")
def _template_db_path(tmp_path_factory: pytest.TempPathFactory) -> Path:
    base_dir = tmp_path_factory.mktemp("template_db")
    db_file = base_dir / "template_paytm_mix.db"
    db = DatabaseManager(db_path=db_file)
    seed_database(db, seed=20261215, force=True)
    seed_initial_experiment(db)
    return db_file


@pytest.fixture()
def seeded_db(tmp_path: Path, _template_db_path: Path) -> DatabaseManager:
    db_file = tmp_path / "test_paytm_mix.db"
    shutil.copy2(_template_db_path, db_file)
    return DatabaseManager(db_path=db_file)
