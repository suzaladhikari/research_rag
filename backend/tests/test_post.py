### While patching always ask the following questions: 
### 1. What does it touch outside itself? Patch those things 
### 2. What decisions does it make ? Test those. 

from unittest.mock import MagicMock , patch, AsyncMock
import pytest 
from fastapi import HTTPException
from botocore.exceptions import ClientError, EndpointConnectionError
import importlib
import uuid
import psycopg2
from backend.app.routes.valid import validate_file

## Helpers : 
### Helper 1: Fresh fake module on every single run 
@pytest.fixture 
def post_check(monkeypatch): ## Fresh fakes for every test 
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
def upload(post_check, monkeypatch):
    monkeypatch.setattr(post_check, "validate_file", AsyncMock(return_value = (b"data", "application/pdf"))) ## mocking what the original validate file returns 
    monkeypatch.setattr(post_check.uuid, "uuid4", lambda: "abc-123")
    file = MagicMock()
    file.filename = "../../evil/report.pdf"
    return file 

### Helper 3: Cur

@pytest.fixture 
def cur(post_check):
    return post_check.connection.cursor.return_value.__enter__.return_value


### Running the tests: 

### Test 1:  
@pytest.mark.asyncio ## Creates the test function for the async and await tasks !
async def test_upload_success(post_check, cur, upload): ## Mocking the posting router
    await post_check.posting_router(upload) ## Runs the funciton postingrouter from post with fake upload file 

    ## Test 0: Did the function actually call validate_file ,a nd di it pass in the upload file I gave it?
    post_check.validate_file.assert_awaited_once_with(upload) ## If it fails it raises, assertion error 

    ### Test1: 

    sql,params = cur.execute.call_args[0] ## What was executed while inserting the documents into the table 
    assert "INSERT INTO documents" in sql ## Is  the sql command 
    assert params == ("abc-123", "report.pdf", "uploaded") ## Are the parameters that are getting inserted are the same vairablaes ? 

 
    ## Test 2: Making sure that the connection commit is called once and the roll back is not called
    post_check.connection.commit.assert_called_once() ## If yes then no returns 
    post_check.connection.rollback.assert_not_called()


    ### Test3 : put object is called once with the following details 
    post_check.s3.put_object.assert_called_once_with(
            Bucket = post_check.BUCKET_NAME,  ##Name of the bucket
            Key = "uploads/abc-123/report.pdf", 
            Body = b"data", 
            ContentType = "application/pdf"
    )

    ## If everything goes as per the setting then the test is passed 

## Happy test : testing whether the validate_file returns proper files or not 
@pytest.mark.asyncio
async def test_validate_file(upload,post_check):
    data, data_type = await post_check.validate_file(upload)
    assert data == b"data"
    assert data_type == "application/pdf"


### Unhappy path test: 
### Meaning teesting what goes wrong 

### Unhappy test 1: What happens if the db fails like inserting into the document database fails 

@pytest.mark.asyncio

async def test_db_insert_fails(post_check, cur, upload): ##What if the test db insert fails
    cur.execute.side_effect = Exception("db down") ## For now setting up the fake return to be an execption error of db down message 

    with pytest.raises(HTTPException) as exc: 
        await post_check.posting_router(upload) ## Wait and see what does post.posting router do and the executed otuput should be an error 
    ## Check 1: 
    post_check.connection.rollback.assert_called_once() ## Rollback should be called atleast 
    ## Check 2: Right error check. If the code is 500
    assert exc.value.status_code == 500 ## Make sure the return code is 500 
    ## Check 3: Right detail check. If the text inside is the text that you wanted
    assert exc.value.detail == "Saving the document failed" ## What text should it be replying 


    post_check.s3.put_object.assert_not_called() ## It shouldnot be called 


### Unhappy test 2: What if s3 fails to put the object 

@pytest.mark.asyncio
async def test_failed_s3_put_object(post_check,cur,upload):
    post_check.s3.put_object.side_effect = ClientError({"Error": {"Code": "500", "Message": "boom"}}, "PutObject") ## S3 fails in here 

    with pytest.raises(HTTPException) as exc:
        await post_check.posting_router(upload) ## Lets see what it returns 

    assert exc.value.status_code == 500 ## Error is raised 
    assert "S3 upload failed" in exc.value.detail

    delete_sql, delete_params = cur.execute.call_args[0]
    assert "DELETE FROM documents" in delete_sql
    assert delete_params == ("abc-123", ) ## The follwoing tuple should be deleted 
    assert post_check.connection.commit.call_count == 2  ## Two times commit should be done 1. successfull additon to the documents and sucssesful removal from the documents.


## Unhappy test 3:Check for the botocore errors 
@pytest.mark.asyncio
async def test_failed_non_client_error(post_check, cur, upload): 
    post_check.s3.put_object.side_effect = EndpointConnectionError(endpoint_url="http://s3")
    with pytest.raises(HTTPException) as exc:
        await post_check.posting_router(upload)

    assert exc.value.status_code == 500
    assert "S3 upload failed" in exc.value.detail


    ### The whole process should first insert the document and if not done then it should also remove the document

    sqls = [c[0][0] for c in cur.execute.call_args_list] ## Looping through all the sql queires
    assert "INSERT INTO documents" in sqls[0] ## Insert should be done
    assert "DELETE FROM documents" in sqls[1] ## Delete should be done 

    assert post_check.connection.commit.call_count == 2 ## Those two sql commits should be done 

### Unhappy test 5: s3 fails and the cleanup fails as well 

@pytest.mark.asyncio
async def test_s3_and_delete_fails(post_check, cur, upload):
    ## What happens if both s3 and delete fails its command
    post_check.s3.put_object.side_effect = EndpointConnectionError(endpoint_url = "http://s3")

    ### Adding the deletion failure as well 
    cur.execute.side_effect = [None, psycopg2.OperationalError("DELETE failed")] ## Setting up the error on the second sql query 
    with pytest.raises(psycopg2.OperationalError, match = "DELETE failed") as exc:
        await post_check.posting_router(upload) ## making sure that it throws error when calling the posting router function 


    assert cur.execute.call_count == 2 ## Making sure the call is called two times
    delete_sql = cur.execute.call_args.args[0]
    assert "DELETE FROM" in delete_sql


### Testing the posting_question_vector 
"""What needs to be mocked ?
sentence_transformers: its return output might be mocked,
"""


VECTORS = [[0.1] * 384] ## Mocking output from the sentence transformers 


## Creating the helpers 
@pytest.fixture
def vectorize_this(post_check, monkeypatch):
    mock = MagicMock(return_value = VECTORS)
    monkeypatch.setattr(post_check, "vectorize_question", mock)
    return mock 

@pytest.fixture 
def uploading_question(post_check, monkeypatch):
    mock = MagicMock(return_value = "x"*50)
    monkeypatch.setattr(post_check, "assert_once" )

@pytest.fixture 
def context(post_check,monkeypatch):
    mock = MagicMock(return_value = "mocked_answer")
    monkeypatch.setattr(post_check, "context_creater", mock)
    return mock


### Setting up the sample output 

### Happy test 
def test_posting_router(post_check,cur, vectorize_this, context):
    sample_output = ("1a2b3c",2,"sample output check",0.25,"abc-123.pdf")
    q = post_check.QuestionStatus(question = "We are running numerous test files")
    cur.fetchall.return_value = [sample_output]
    results = post_check.posting_question_vector(q)
    vectorize_this.assert_called_once_with("We are running numerous test files") ## Jut to follow the process 
    cur.execute.assert_called_once()
    sql,params = cur.execute.call_args[0]
    assert "SELECT" in sql and "FROM chunks" in sql 
    assert "LIMIT 5" in sql
    assert params == (VECTORS,VECTORS)

    ## Checking if the sample output matches what needs to be sent to the context creater 
    similar_details = {"results" : [{"file_id" : r[0], "chunk_index" : r[1], "text": r[2], "similarity": float(r[3]), "file_name": r[4]} for r in cur.fetchall.return_value]}
    context.assert_called_once_with(similar_details, q) ## Making sure the context is called 
    assert results == {"output": context.return_value} ##

## Unhappy tests: 

## Unhappy test 1: What if the sql call fails 
def test_sql_call_failure(post_check, cur, context):
    q = post_check.QuestionStatus(question = "We are running numerous tests files") 
    cur.execute.side_effect = Exception("db down")
    with pytest.raises(Exception, match="db down") as exc:
        post_check.posting_question_vector(q)

    context.assert_not_called() ## Making sure the context creater is not called 

## Unhappy test 2: 
def test_vectorize_question_fails(post_check,cur, vectorize_this):
    q = post_check.QuestionStatus(question = "We are running numerous tests files") 
    vectorize_this.side_effect = Exception("failed to vectorize")
    with pytest.raises(Exception, match = "failed to vectorize"):
        post_check.posting_question_vector(q)
    cur.execute.assert_not_called() ## The context is not called 

## Unhappy test 3 : 
def test_fetchall_returns_nothing(post_check,cur, context):
    q = post_check.QuestionStatus(question = "We are running numerous tests files")
    cur.fetchall.return_value = []
    result = post_check.posting_question_vector(q)
    context.assert_called_once_with({"results" :[]}, q)
    assert result == {"output": context.return_value}

## Unhappy test 4: 
def test_fetchall_fails(post_check, cur, context):
    q = post_check.QuestionStatus(question = "We are running numerious test files")
    cur.fetchall.side_effect = Exception("failed fetching")
    with pytest.raises(Exception, match = "failed fetching"):
        post_check.posting_question_vector(q) 
    context.assert_not_called()


### Unhappy test 5: Context Creater generates the error 
def test_failed_context_creater(post_check, cur, context):
    sample_output = ("1a2b3c",2,"sample output check",0.25,"abc-123.pdf")
    q =post_check.QuestionStatus(question = "We are running numerious test files")
    cur.fetchall.return_value = [sample_output] ## Sample output is given 
    context.side_effect = Exception("failed context")
    with pytest.raises(Exception, match = "failed context"):
        post_check.posting_question_vector(q)
    post_check.context_creater.assert_called_once()


### Function test: Documents endpoint 
### Happy test : checking if the documents function runs smoothly

def test_documents(post_check, cur):
    sample_return = ("abc-123", "abc.pdf", "uploaded")
    cur.fetchall.return_value = [sample_return]
    results = post_check.documents()
    sql = cur.execute.call_args[0][0]
    assert "select file_id" in sql.lower()
    assert "from documents" in sql.lower()
    # assert results == [{"file_id":"abc-123", "file_name":"abc.pdf", "status":"uploaded"}]
    assert results == [{"file_id":r[0], "file_name":r[1], "status":r[2]} for r in [sample_return]]
### Unhappy test 1: what if fetchall returns nothing 

def test_fetchall_returns_nothing(post_check, cur):
    cur.fetchall.return_value = []
    results = post_check.documents()
    cur.execute.assert_called_once()
    assert results == []

### Unhappy test 2: what if db is down 
def test_db_down_documents(post_check,cur):
    cur.execute.side_effect = Exception("db down")
    with pytest.raises(Exception, match = 'db down'):
        post_check.documents()
    cur.fetchall.assert_not_called()


## Unhappy test 4: What if the fetchall fails as well?
def test_fetchall_fails(post_check, cur):
    cur.fetchall.side_effect = Exception("failed fetching")
    with pytest.raises(Exception, match = "failed fetching"):
        post_check.documents()
    cur.fetchall.assert_called_once()


### Mocking the delet object 
### Happy test for the delete bojec t

def test_delete_object(post_check, cur):
    file_id = str(uuid.uuid4())
    cur.fetchone.return_value = ("abc.pdf", )
    cur.rowcount = 1
    results = post_check.delete_object(file_id)
    calls = cur.execute.call_args_list
    assert "select file_name" in calls[0].args[0].lower() ## Must have this 
    assert calls[0].args[1] == (file_id, )
    cur.fetchone.assert_called_once()
    assert "delete from chunks" in calls[1].args[0].lower() ## delete from chunks haveit
    assert calls[1].args[1] == (file_id, )
    assert "delete from documents" in calls[2].args[0].lower()
    assert calls[2].args[1] == (file_id, )
    post_check.s3.delete_object.assert_called_with(Bucket = "test-bucket", Key = f"uploads/{file_id}/abc.pdf")
    assert results == {"deleted":file_id}

### Unhappy test 1: 
### Invalid uuid 

def test_invlaid_uuid_return(post_check,cur):
    with pytest.raises(HTTPException) as e:
        post_check.delete_object("no-a-uuid")
    assert e.value.status_code == 400
    assert e.value.detail == "Invalid file id"
    cur.execute.assert_not_called()
    post_check.connection.commit.assert_not_called()
    post_check.s3.delete_object.assert_not_called()

## Unhappy test 2: 
### Cur fetch one returns None: 

def test_cur_fetchone_returns_none(post_check,cur):
    cur.fetchone.return_value = None
    with pytest.raises(HTTPException) as exc:
        post_check.delete_object(str(uuid.uuid4()))
    assert exc.value.status_code == 404
    assert exc.value.detail == "Document not found"
    assert cur.execute.call_count == 1
    post_check.connection.commit.assert_not_called()
    post_check.s3.delete_object.assert_not_called() 

### Unhappy test 3: 
### Eventhough fetchone returns a rwo the callcount == 0 

def test_callcount_is_zero(post_check,cur):
    cur.fetchone.return_value = ("abc.pdf",)
    cur.rowcount = 0
    with pytest.raises(HTTPException) as exc:
        post_check.delete_object(str(uuid.uuid4()))
    assert exc.value.status_code == 404 
    assert exc.value.detail == "Document not found"
    cur.fetchone.assert_called_once()
    post_check.connection.rollback.assert_called_once()
    post_check.connection.commit.assert_not_called()
    post_check.s3.delete_object.assert_not_called() 

### Unhappy test 4: 
### What if the db fails

def test_db_fails_to_load(post_check,cur):
    cur.fetchone.return_value = ("abc.pdf", )
    cur.execute.side_effect = [None, Exception("boom")]
    with pytest.raises(HTTPException) as exc:
        post_check.delete_object(str(uuid.uuid4()))
    assert exc.value.status_code == 500
    assert exc.value.detail == "Deleting document failed"
    cur.fetchone.assert_called_once()
    post_check.connection.rollback.assert_called_once()
    post_check.connection.commit.assert_not_called()
    post_check.s3.delete_object.assert_not_called()     
