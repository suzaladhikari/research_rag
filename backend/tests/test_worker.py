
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

