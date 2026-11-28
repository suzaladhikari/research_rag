## This is the testing file that tests the posting router 

from unittest.mock import MagicMock 
import pytest 

BUCKET = "test_bucket"
FILE_NAME = "abc-123"

def testin_router_valid_upload(monkeypatch):
    ## Overwriting an environment variable for the sake of the single test 
    monkeypatch.setenv("DATABASE_URL", "postgresql://test") ## Overriding the database url 
    monkeypatch.setenv("GEMINI_API_KEY", "test-key") ## Overriding the test key 
    monkeypatch.setenv("BUCKET_NAME", "test-bucket") ## Overriding bucket name instead of the real bucket name we will give the test-bucket whenever the os.getenv("BUCKET_NAME") is called ! 