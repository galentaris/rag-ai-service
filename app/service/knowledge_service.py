import uuid
import os

from langchain_text_splitters import MarkdownHeaderTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import Chroma

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CHROMA_PATH = os.path.join(BASE_DIR, "chromadb")
COLLECTION_NAME = "teramedik"

# Fungsi untuk breakdown markdown menjadi chunk
def chunk_markdown(content):
    splitter = MarkdownHeaderTextSplitter(
        headers_to_split_on=[
            ("#", "Header 1"),
            ("##", "Header 2"),
            ("###", "Header 3"),
            ("####", "Header 4"),
            ("#####", "Header 5"),
            ("######", "Header 6"),
        ]
    )

    chunks = splitter.split_text(content)

    # Fixing Metadata
    for chunk in chunks:
        relevant_header = max(chunk.metadata.keys(), key=lambda h: int(h.split()[-1]))
        chunk.metadata = {relevant_header: chunk.metadata[relevant_header]}
        chunk.metadata["id"] = str(uuid.uuid4())

    return chunks

def get_retriever(k: int = 3):
    vectorstore = Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function=OpenAIEmbeddings(),
        persist_directory=CHROMA_PATH
    )

    retriever = vectorstore.as_retriever(search_kwargs={"k": k})

    return retriever