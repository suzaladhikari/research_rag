### This will be the streamlit app 
import streamlit as st

st.set_page_config(
    page_title="DocuQuery",
    page_icon="📄",
    layout="wide",
)

st.title("DocuQuery: Document Q&A on AWS")
st.header("A retrieval-augmented document Q&A app: upload PDFs, and it chunks, embeds and searches them to answer your questions with Gemini, running on AWS.")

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