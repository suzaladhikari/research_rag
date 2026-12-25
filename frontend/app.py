### This will be the streamlit app 
import streamlit as st

st.set_page_config(
    page_title="DocuQuery",
    page_icon="📄",
    layout="wide",
)

st.title("DocuQuery: Document Q&A on AWS")
st.header("A retrieval-augmented document Q&A app: upload PDFs, and it chunks, embeds and searches them to answer your questions with Gemini, running on AWS.")

st.divider()
st.header("Frequently Asked Questions")

faqs = {
    "What is DocuQuery?":
        "A web app that answers questions about your uploaded PDFs.",

    "How does it work?":
        "It splits PDFs into chunks, embeds them, finds the most "
        "relevant ones and has Gemini answer from them.",

    "What makes it special?":
        "It's a full cloud pipeline, not just an API wrapper: "
        "S3, SQS with a dead-letter queue, a background worker, "
        "pgvector, ECS Fargate and Terraform.",

    "What files are supported?":
        "PDFs with selectable text. Scanned images aren't read.",

    "Can answers be wrong?":
        "Yes. Check important ones against the document."
}

for question, answer in faqs.items():
    with st.expander(question):
        st.markdown(answer)
st.divider()
st.subheader("Technology Stack")

base_url = "https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons"

tech_stack = {
    "Python": "python/python-original.svg",
    "Streamlit": "streamlit/streamlit-original.svg",
    "FastAPI": "fastapi/fastapi-original.svg",
    "AWS": "https://commons.wikimedia.org/wiki/File:Amazonwebservices-original-wordmark.svg",
    "PostgreSQL": "postgresql/postgresql-original.svg",
    "Docker": "docker/docker-original.svg",
    "Terraform": "terraform/terraform-original.svg",
    "GitHub Actions": "githubactions/githubactions-original.svg"
}


cols = st.columns(4)

for i, (name, logo) in enumerate(tech_stack.items()):
    with cols[i % 4]:
        st.image(f"{base_url}/{logo}", width=45)
        st.caption(name)