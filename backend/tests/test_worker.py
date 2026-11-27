
# backend/tests/test_worker.py

from unittest.mock import MagicMock ## Mocking the AWS by fake s3 and sqs services
import pytest ## To test each function
from backend.app.worker import process_file


### Setting up the mocked varibales 
BUCKET = "test_bucket"
FILE_ID = "abc-123"
KEY = f"uploads/{FILE_ID}/sample.pdf"
CHUNKS = ["chunk one", "chunk two"]
VECTORS = [[0.1] * 384, [0.2] * 384]

@pytest.fixture
def mocks(monkeypatch): ## The pytest.fixture tells to run this setup function when a test asks for it 
    s3 = MagicMock()
    def fake_download(bucket, key, path):
        with open(path, "wb") as f: 
            f.write(b"fake pdf bytes")
    s3.download_file.side_effect = fake_download ## when ever some one calls the download file 


    ## Creating a fake database connection cursor 
    cur = MagicMock()
    cur.fetchone.return_value = ("sample.pdf", )