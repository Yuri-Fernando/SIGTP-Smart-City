import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'backend'))
from sigtp.seed import seed  # noqa: E402


@pytest.fixture(scope="session")
def seeded_template(tmp_path_factory):
    """Seed once per session (migrations + both synthetic demos); each test gets its own copy."""
    template = tmp_path_factory.mktemp("template") / "template.db"
    seed(template)
    return template


@pytest.fixture
def demo_db(tmp_path, monkeypatch, seeded_template):
    db = tmp_path / 'test.db'
    shutil.copyfile(seeded_template, db)
    monkeypatch.setenv('SIGTP_DB', str(db))
    seed(db)  # idempotent: must not duplicate anything on an already seeded database
    return db
