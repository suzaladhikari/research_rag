
# backend/tests/test_worker.py

import sys
from unittest.mock import MagicMock
import pytest

sys.modules["sentence_transformers"] = MagicMock()
sys.modules["pgvector"] = MagicMock()
sys.modules["pgvector.psycopg2"] = MagicMock()

import psycopg2
psycopg2.connect = MagicMock()

from backend.app import worker
from backend.app.worker import process_file
from fastapi import HTTPException

### Setting up the mocked varibales 
BUCKET = "test_bucket"
FILE_ID = "abc-123"
KEY = f"uploads/{FILE_ID}/sample.pdf"
CHUNKS = ["chunk one", "chunk two"]
VECTORS = [[0.1] * 384, [0.2] * 384]

@pytest.fixture
def mocks(monkeypatch): ## The pytest.fixture tells to run this setup function when a test asks for it 
    s3 = MagicMock()
    def fake_download(bucket, key, path): ## this is the mocking of the download file 
        with open(path, "wb") as f: 
            f.write(b"fake pdf bytes")
    s3.download_file.side_effect = fake_download ## when ever some one calls the download file 


    ## 
    cur = MagicMock() ### Fake database cursor
    cur.fetchone.return_value = ("sample.pdf", ) ## Simulate finding a database row whose file_name is sample_pdf. Mocking the cursor in process file which does the same operation where the file_name is different 

    conn = MagicMock() ## fake data base connection 
    conn.cursor.return_value.__enter__.return_value = cur ## Gives the process file the fake connection when it enters with this " connection.cursor()"


    ## Fake register to replace register_into_databse function in original worker

    register = MagicMock() ## This imitates the register_into_database function 
    ns = MagicMock()

    monkeypatch.setattr(worker, "s3", s3)
    ## Here worker.s3 = s3, what it does is when the process file runs the s3 client , the s3.download_file() gets called in the test file, which runs the fake downalod and writes the dummy bites and the original s3 gets restored 
    monkeypatch.setattr(worker, "connection", conn) ## So when worker.connection runs in the process_file, worker.connection is called, which in test file creates the fake connection to the worker which is done by veribale conn
    monkeypatch.setattr(worker, "extract_text" , MagicMock(return_value = "some text " * 50 )) ## instead of running the worker.extract_text and its output this returns the random text which fulfills the job of the orignal worker.extract_test i.e to return the text from the pdf 
    monkeypatch.setattr(worker, "chunk_text", MagicMock(return_value = CHUNKS)) ## Return chunks by doing the same job that the worker.chunk_text does 
    monkeypatch.setattr(worker, "vectorize_chunks", MagicMock(return_value = VECTORS)) ##Return the vectors 
    monkeypatch.setattr(worker, "register_into_database", register) ## register gets called whenever the worker.regsiter_into_database gets called.
    monkeypatch.setattr(worker, "sentence_model", MagicMock(encode=MagicMock(return_value=VECTORS)))
    ns.s3, ns.cur, ns.register = s3,cur, register 
    

    return ns 


### Test 1 : Checking if the s3.downloadfile are in order and match the bucket and the key we passed

def test_downloads_from_correct_bucket_and_key(mocks):
    process_file(BUCKET, KEY)
    args = mocks.s3.download_file.call_args.args ## List of all the arguments passed while calling the download function 
    assert args[0] == BUCKET ## Just to make sure that the first argument is the bucket 
    assert args[1] == KEY  ## The second argument is the key 


### Test 2: Asking process_file() does it hand the right data to register_into_database()

def test_what_work_gives_to_register_into_database(mocks):
    mocks.cur.fetchone.return_value = ("original-paper.pdf",)
    process_file(BUCKET, KEY) ## The functions that the process file will use has already been replaced by the temporary mocking features created in mocks function
    args = mocks.register.call_args.args ## List of paramers passed into the register_into_database
    assert args[0] == CHUNKS
    assert args[1] == VECTORS
    assert args[2] == FILE_ID
    assert args[3] == "original-paper.pdf"


### Test 3 : Checking if the process_file notifies if the s3 fails to download the file 
def test_process_file_notifies_s3_failure(mocks):
    mocks.s3.download_file.side_effect = Exception("Boom!") ## It raises the exception "Boom" instead of returning. This creates wllows to test if the process file works or not 
    with pytest.raises(Exception, match="Boom!"):  ###Exception check 
        process_file(BUCKET, KEY) ## Checks if the process file fails or not 
    mocks.register.assert_not_called()  ## If the worker calls the register_into_databse then the given featuer fails 

## Test 4: what if there is no such file_id and the databse returns None
def test_what_if_s3_bucket_returns_none(mocks):
    mocks.cur.fetchone.return_value = None 
    with pytest.raises(HTTPException):
        process_file(BUCKET, KEY)
    mocks.register.assert_not_called()

## Test 5: Checking if the extract_text, chunk_text, vectorize_chunks, returns None, does the process file run and register into the database or not 
def test_empty_text_register_nothing(mocks, monkeypatch):
    monkeypatch.setattr(worker, "extract_text" , MagicMock(return_value = ""))
    monkeypatch.setattr(worker, "chunk_text", MagicMock(return_value = []))
    monkeypatch.setattr(worker, "vectorize_chunks", MagicMock(return_value = []))
    process_file(BUCKET, KEY) ## Running hte process file with the empty text, chunk, and vectorized chunks
    mocks.register.assert_not_called() ## Error if it gets called since there is nothing ! 