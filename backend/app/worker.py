import boto3
import json 
import urllib.parse
from dotenv import load_dotenv
import os 
import psycopg2
from pgvector.psycopg2 import register_vector
import tempfile
from pypdf import PdfReader
import numpy as np
from sentence_transformers import SentenceTransformer
from fastapi import HTTPException
load_dotenv()
### Creating connection with the database 
url = os.getenv("DATABASE_URL")
connection = psycopg2.connect(url) if url else psycopg2.connect(host = os.getenv("DB_HOST"), dbname = os.getenv("DB_NAME"), user = os.getenv("DB_USER"), passowrd = os.getenv("DB_PASSWORD"), port = 5432) ## Connecting with the database
register_vector(connection) ##The connection now accepts the column with the vecor format as well

### Tranformer model to be used
sentence_model = SentenceTransformer('all-MiniLM-L6-v2')

SQS_URL = os.getenv("SQS_URL")
sqs = boto3.client("sqs", region_name="us-east-1")
s3 = boto3.client("s3", region_name="us-east-1")

## Registering into the database 
def register_into_database(chunks,vectors, file_id, file_name):
    ## Creating rows
    rows = [
        (f"{file_id}_{i}", file_id, i, text, np.array(emb), file_name) for i, (text,emb) in enumerate(zip(chunks, vectors))
    ]
    with connection.cursor() as cur: ## Used to add the record in the database
        cur.executemany(
            """
            INSERT INTO chunks (id, file_id, chunk_index, chunks, embedding, file_name)
            VALUES (%s, %s, %s, %s, %s, %s)
            """, 
            rows
        )
    connection.commit() ## Commited the connection or stored in thedatabse 

### Extracting the text from the pdf 
def extract_text(path: str) -> str:
    reader = PdfReader(path)
    pages = [page.extract_text() or "" for page in reader.pages] ## Extracted the text of each page
    return "\n".join(pages).strip()

### Editing the chunks 
def chunk_text(text, chunk_size: int = 1000, overlap: int = 100) -> list[str]: ## Each chunk will be the size of 1000
    chunks = []
    start = 0 
    while start < len(text):
        chunks.append(text[start:start+chunk_size])
        start += chunk_size - overlap
    return chunks
## Creating the embedding vectors for the chunks 
def vectorize_chunks(chunks: list[str]) ->list[list[float]]: ## Each vector will be the size of 384 
    vectors = sentence_model.encode(
        chunks, 
        batch_size=64, 
        normalize_embeddings=True,
        show_progress_bar=False
    ) 
    return vectors.tolist()

def process_file(bucket_name:str, key:str) -> None:
    ## Creating a temp directory just to store the file, the directory will be deleted once the whole with command gets deleted
    with tempfile.TemporaryDirectory() as tmp_dir:
        local_path = os.path.join(tmp_dir, os.path.basename(key))
        s3.download_file(bucket_name, key, local_path) ## File gets downloaded to the local path 
        size = os.path.getsize(local_path) ## Size of the file that just got downloaded 
        file_id = key.split("/")[1]
        print(f"Download s3://{bucket_name}/{key}, (size = {size})")
        text = extract_text(local_path)
        with connection.cursor() as cur:
            cur.execute("SELECT file_name FROM documents WHERE file_id = %s", (file_id, ))
            row = cur.fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Document not found")
        file_name = row[0]
        if not text:
            print(f"no text found in {key}")
        chunks = chunk_text(text)
        if not chunks:
            print(f"no text found in {key}")
            return 
        vectors = vectorize_chunks(chunks)
        register_into_database(chunks,vectors, file_id, file_name)

        # print(f"For the text with size {len(text)} total of {len(chunks[0])} chunks have been created")
        # print(f"For the text with size {len(text)} total of {len(vectors[0])} vectors have been created")
def main():
    while True: 
        respones = sqs.receive_message(
            QueueUrl = SQS_URL,  ## Extracting the message from the given queue
            MaxNumberOfMessages = 5,  ## Maximum number of message to pollout at once
            WaitTimeSeconds = 20 ## Total Wait time 
        )
        for msg in respones.get("Messages", []):
            body = json.loads(msg["Body"])
        ### Skipping the one time test message that s3 sends 
            if body.get("Event") == 's3:TestEvent':
                sqs.delete_message(QueueUrl = SQS_URL, ReceiptHandle = msg["ReceiptHandle"] )
                continue

            ### Looping through the sqs messages

            for record in body["Records"]:
                bucket_name = record['s3']['bucket']['name']## Extracting the name of the bucket
                uploaded_file = record['s3']['object']['key'] ## Name of the file
                key = urllib.parse.unquote_plus(uploaded_file) ## This will give the format of  filename the way it is stored in the s3 
                process_file(bucket_name, key)

            sqs.delete_message(QueueUrl=SQS_URL, ReceiptHandle=msg["ReceiptHandle"])

while __name__ == '__main__':
    main()