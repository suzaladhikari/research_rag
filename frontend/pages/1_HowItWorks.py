import streamlit as st 

st.title("How DocuQuery Works")

st.markdown("""
DocuQuery is an AI-powered document question-answering application that allows you to interact with your PDF documents using natural language.
Instead of manually searching through lengthy documents, you can simply upload a PDF, ask questions, and receive answers based on the relevant information retrieved from your document.
Behind this simple interface is a cloud-based Retrieval-Augmented Generation (RAG) pipeline that handles document processing, storage, retrieval, and response generation.
""")

st.warning("""
**Disclaimer**
DocuQuery relies on artificial intelligence to generate answers. Although the application retrieves relevant information from your uploaded documents, AI-generated responses may contain inaccurate, incomplete, or misleading information.
Users are strongly encouraged to verify important information against the original documents before relying on any generated response.
""", icon="⚠️")

st.divider()
st.subheader("From Upload to Answer")
st.markdown("A look at what happens behind the scenes when you upload a document and ask a question.")

steps = [
    ("01", "Document Upload", "Your PDF is sent to the backend and securely stored in an S3 bucket.", "Streamlit · FastAPI · Amazon S3"),
    ("02", "Message Queuing", "A message is queued for background processing without blocking the upload request.", "Amazon SQS"),
    ("03", "Background Processing", "A dedicated worker extracts text from the PDF and divides it into smaller chunks.", "ECS Fargate · PyPDF"),
    ("04", "Embedding & Storage", "Text chunks are converted into 384-dimensional vectors and stored in the database.", "MiniLM · PostgreSQL · pgvector"),
    ("05", "Question & Retrieval", "Your question is embedded to retrieve the most semantically relevant document chunks.", "Vector Similarity · HNSW"),
    ("06", "Answer Generation", "Gemini uses the retrieved context and your question to generate an answer.", "Google Gemini")
]

for start in range(0, len(steps), 3):
    cols = st.columns(3)
    for col, (number, title, description, technology) in zip(cols, steps[start:start + 3]):
        with col:
            st.caption(f"STEP {number}")
            st.markdown(f"**{title}**")
            st.write(description)
            st.caption(technology)
    st.write("")

st.divider()
st.title("Question Flow")

st.graphviz_chart("""
digraph {
    rankdir=LR;
    node [shape=box, style="rounded,filled", fillcolor="#1E293B", fontcolor="white", color="#64748B", fontname="Arial", margin="0.2,0.15"];
    edge [color="#94A3B8", arrowsize=0.8];

    Question [label="Question"];
    Embedding [label="Embedding"];
    Search [label="Similarity Search"];
    Gemini [label="Gemini"];
    Answer [label="Answer"];

    Question -> Embedding -> Search -> Gemini -> Answer;
}
""")

st.caption("From a user's question to a context-aware AI-generated answer.")

st.divider()
st.subheader("Key Design Choices")

col1, col2, col3 = st.columns(3)

with col1:
    st.markdown("**Asynchronous Processing**")
    st.write("Documents are processed in the background, keeping the application responsive.")
    st.caption("Scalability · Amazon SQS")

with col2:
    st.markdown("**Dead-Letter Queue**")
    st.write("Repeatedly failed tasks are isolated without disrupting the main processing pipeline.")
    st.caption("Reliability · Fault tolerance")

with col3:
    st.markdown("**HNSW Index**")
    st.write("Approximate nearest-neighbor search enables faster retrieval of relevant document chunks.")
    st.caption("Performance · pgvector")

### Developers section 
with st.sidebar:
    st.divider()
    st.markdown("#### About the Developer")
    st.markdown("**Sujal Adhikari**")
    st.caption("Computer Science & Mathematics student passionate about AI, machine learning, and cloud engineering.")

    st.markdown("""
    [Portfolio](https://suzaladhikari.github.io/portfolio_w/) · [LinkedIn](https://www.linkedin.com/in/sujaladhikari3) · [GitHub](https://github.com/suzaladhikari) · [Email](mailto:sujal.adhikari.ds@gmail.com)
    """)

    st.caption("Built with curiosity and a passion for learning.")