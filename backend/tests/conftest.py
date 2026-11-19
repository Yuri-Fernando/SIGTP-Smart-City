import os
import sys
from pathlib import Path
import pytest
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'backend'))
from sigtp.seed import seed
@pytest.fixture
def demo_db(tmp_path,monkeypatch):
    db=tmp_path/'test.db';monkeypatch.setenv('SIGTP_DB',str(db));seed(db);return db
