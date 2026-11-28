## This is the testing file that tests the posting router 

from unittest.mock import MagicMock , patch
import pytest 

BUCKET = "test_bucket"
FILE_NAME = "abc-123"

def testin_router_valid_upload(monkeypatch):
    ## Overwriting an environment variable for the sake of the single test. 
    ### These all are imported when the main file runs so !
    monkeypatch.setenv("DATABASE_URL", "postgresql://test") ## Overriding the database url 
    monkeypatch.setenv("GEMINI_API_KEY", "test-key") ## Overriding the test key 
    monkeypatch.setenv("BUCKET_NAME", "test-bucket") ## Overriding bucket name instead of the real bucket name we will give the test-bucket whenever the os.getenv("BUCKET_NAME") is called ! 


    ### Temporarily replacing the real object which might be needed while doing the real test 
    with (patch("psycopg2.connect") as connect, patch("pgvector.psycopg2.register_vector"), patch("boto3.client") as boto_client, patch("google.genai.Client"), patch("sentence_transformers.SentenceTransformer")):
        from backend.app.routes import post ## Since all the imports needed to import routes are temporarily replaced and patched, we can import post
