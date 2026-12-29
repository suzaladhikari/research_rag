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

## Results

Manual spot checks on small test sets.

| Document | Correct |
|---|---|
| NIST CSF 2.0 | 8/9 |
| NIST SP 800-63B-4 | 9/9 |
| Research paper | 10/10 |
| Resume | 9/10 |

**Known limitations**
- List questions can be incomplete: 8 of 10 OWASP LLM risks were returned, with
  table-of-contents chunks crowding retrieval.
- Title and author questions often miss on similarity alone, so the first chunk
  of the top-matching file is always added.
- Search spans all uploaded files; there is no per-document filter.

