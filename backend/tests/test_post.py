### While patching always ask the following questions: 
### 1. What does it touch outside itself? Patch those things 
### 2. What decisions does it make ? Test those. 

from unittest.mock import MagicMock , patch
import pytest 
import importlib

@pytest.fixture 
def testin_router_valid_upload(monkeypatch): ## Fresh fakes for every test 
    ## Overwriting an environment variable for the sake of the single test. 
    ### These all are imported when the main file runs so !
    monkeypatch.setenv("DATABASE_URL", "postgresql://test") ## Overriding the database url 
    monkeypatch.setenv("GEMINI_API_KEY", "test-key") ## Overriding the test key 
    monkeypatch.setenv("BUCKET_NAME", "test-bucket") ## Overriding bucket name instead of the real bucket name we will give the test-bucket whenever the os.getenv("BUCKET_NAME") is called ! 


    ### Temporarily replacing the real object which might be needed while doing the real test 
    with (patch("psycopg2.connect") as connect, patch("pgvector.psycopg2.register_vector"), patch("boto3.client") as boto_client, patch("google.genai.Client"), patch("sentence_transformers.SentenceTransformer")):
        module = importlib.import_module("backend.app.routes.post") 

    db = connect.return_value 

