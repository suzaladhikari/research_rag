
# backend/tests/test_worker.py

from unittest.mock import MagicMock ## Mocking the AWS by fake s3 and sqs services
import pytest ## To test each function
from backend.app.worker import process_file


### Setting up the mocked varibales 


