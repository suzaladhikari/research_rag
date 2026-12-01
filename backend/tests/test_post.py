### While patching always ask the following questions: 
### 1. What does it touch outside itself? Patch those things 
### 2. What decisions does it make ? Test those. 

from unittest.mock import MagicMock , patch, AsyncMock
import pytest 
import importlib
import uuid

## Helpers : 
### Helper 1: Fresh fake module on every single run 
@pytest.fixture 
def post(monkeypatch): ## Fresh fakes for every test 
    ## Overwriting an environment variable for the sake of the single test. 
    ### These all are imported when the main file runs so !
    monkeypatch.setenv("DATABASE_URL", "postgresql://test") ## Overriding the database url 
    monkeypatch.setenv("GEMINI_API_KEY", "test-key") ## Overriding the test key 
    monkeypatch.setenv("BUCKET_NAME", "test-bucket") ## Overriding bucket name instead of the real bucket name we will give the test-bucket whenever the os.getenv("BUCKET_NAME") is called ! 


    ### Temporarily replacing the real object which might be needed while doing the real test 
    with (patch("psycopg2.connect") as connect, patch("pgvector.psycopg2.register_vector"), patch("boto3.client") as boto_client, patch("google.genai.Client"), patch("sentence_transformers.SentenceTransformer")):
        module = importlib.import_module("backend.app.routes.post") ### When python imports a module, it does two things: It runs the file from top to botoom and then store it on sys.modules,
        importlib.reload(module) ## Instaed of the real function the mock is stored
        yield module



### Helper 2: Validate file outcome 
### Instead of running the validate file it fakes it so that we can actually test what we want 

@pytest.fixture ## It is all about setup and reusse 
def upload(post, monkeypatch):
    monkeypatch.setattr(post, "validate_file", AsyncMock(return_value = (b"data", "application/pdf"))) ## mocking what the original validate file returns 
    monkeypatch.setattr(post.uuid, "uuid4", lambda: "abc-123")
    file = MagicMock()
    file.filename = "../../evil/report.pdf"
    return file 



### Running the tests: 

### Test 1:  
@pytest.mark.asyncio ## Creates the test function for the async and await tasks !
async def test_upload_success(post, cur, upload): ## Mocking the posting router
    await post.posting_router(upload) ## Runs the funciton postingrouter from post with fake upload file 
    post.validate.assert_awaited_once_with(upload) ## The fkae validate_file has to hand back two things in a tuple
    upload.filename = "report.pdf"
    ## Patching the file id 
    patch.object(post.uuid, "uuid4", return_value = "abc-123") ## Patches and replaces the value with abc-123

    ## Now our post.key will be f"uploads/report.pdf/abc-123"



