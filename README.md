# DocuQuery 

DocuQuery is a retrieval-augmented generation (RAG) app on AWS. Uploads are
processed asynchronously: S3 events go to an SQS queue (with a dead-letter
queue), and a worker chunks, embeds and stores the text in PostgreSQL/pgvector.
Questions retrieve the most similar chunks, which Gemini uses to answer.

**Stack:** FastAPI, Streamlit, sentence-transformers, pgvector, Gemini,
ECS Fargate, S3, SQS, RDS, ECR, Terraform, GitHub Actions

## Architecture

```mermaid
flowchart LR
  User --> ALB --> UI[Streamlit UI]
  UI -->|Service Connect| API[FastAPI]
  API -->|upload PDF| S3
  S3 -->|event| SQS
  SQS --> Worker
  SQS -.->|failed messages| DLQ
  Worker -->|fetch PDF| S3
  Worker -->|chunks + embeddings| DB[(RDS pgvector)]
  API -->|similarity search| DB
  API -->|context + question| Gemini
```

**Ingestion:** the API stores the PDF in S3, which queues an event in SQS. The
worker chunks, embeds and indexes it (HNSW).

**Query:** the API embeds the question, retrieves the top 8 chunks plus the
first chunk of the best-matching file, and asks Gemini for a cited answer.

UI, API and worker run as separate ECS Fargate services, provisioned with Terraform.
