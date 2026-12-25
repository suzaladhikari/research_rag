### This will be the streamlit app 
import streamlit as st

st.set_page_config(
    page_title="DocuQuery",
    page_icon="📄",
    layout="wide",
)

st.title("DocuQuery: Document Q&A on AWS")
st.header("A retrieval-augmented document Q&A app: upload PDFs, and it chunks, embeds and searches them to answer your questions with Gemini, running on AWS.")

st.subheader("What is DocuQuery")

