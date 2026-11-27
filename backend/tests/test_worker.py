
# backend/tests/test_worker.py
from backend.app.worker import process_file

def test_import_works():
    assert callable(process_file)