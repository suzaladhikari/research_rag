# DocuQuery 

DocuQuery is a retrieval-augmented generation (RAG) app on AWS. Uploads are
processed asynchronously: S3 events go to an SQS queue (with a dead-letter
queue), and a worker chunks, embeds and stores the text in PostgreSQL/pgvector.
Questions retrieve the most similar chunks, which Gemini uses to answer.

**Stack:** FastAPI, Streamlit, sentence-transformers, pgvector, Gemini,
ECS Fargate, S3, SQS, RDS, ECR, Terraform, GitHub Actions
