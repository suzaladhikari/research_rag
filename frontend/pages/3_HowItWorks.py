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
st.title("Upload Flow: From Your First Upload to Your First Answer")

st.markdown("Ever wondered what happens behind the scenes when you upload a document and ask a question? Let's walk through the entire journey, from uploading your first PDF to receiving your first AI-generated answer.")

st.subheader("1. 📤 Document Upload")
st.markdown("When you upload a PDF through the Streamlit interface, the document is sent to the FastAPI backend, which stores the original file in an Amazon S3 bucket.")

st.subheader("2. 📬 Message Queuing")
st.markdown("Once the document is uploaded, the backend sends a message to Amazon SQS. Instead of making you wait for the entire document to be processed, DocuQuery uses asynchronous processing to handle this task in the background.")

st.subheader("3. ⚙️ Background Processing")
st.markdown("A background worker running on AWS ECS Fargate retrieves the message from the queue, downloads the PDF from S3, extracts its text, and divides it into smaller, manageable chunks.")

st.subheader("4. 🧠 Embedding and Storage")
st.markdown("Each text chunk is converted into a 384-dimensional numerical representation, known as a vector embedding, using the all-MiniLM-L6-v2 embedding model. These embeddings and their corresponding text chunks are stored in an Amazon RDS PostgreSQL database using the pgvector extension.")

st.subheader("5. 🔍 Question and Retrieval")
st.markdown("When you ask a question, your question is converted into a vector embedding using the same embedding model. DocuQuery performs a vector similarity search to retrieve the most semantically relevant chunks from your document.")

st.subheader("6. 🤖 Answer Generation")
st.markdown("The retrieved text chunks, along with your original question, are passed to Google's Gemini model. Gemini uses this context to generate an answer, which is then displayed through the Streamlit interface.")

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