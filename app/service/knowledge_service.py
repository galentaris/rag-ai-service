import os

import chromadb
from langchain_text_splitters import MarkdownHeaderTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import Chroma

CHROMA_PATH = os.getenv("CHROMA_PATH", "/app/chromadb_persistent_data")
CHROMA_HOST = os.getenv("CHROMA_HOST", "chromadb")
CHROMA_PORT = int(os.getenv("CHROMA_PORT", "8000"))

class KnowledgeService:
    def __init__(self):
        self.chroma_client = chromadb.HttpClient(host=CHROMA_HOST, port=CHROMA_PORT)
        
        # Inisialisasi fungsi embedding
        self.embedding_function = OpenAIEmbeddings()

    def parse_markdown(self, content):
        """
        Parse Markdown content into chunks
        """
        splitter = MarkdownHeaderTextSplitter(
            headers_to_split_on=[
                ("#", "title"),
                ("##", "title"),
                ("###", "title"),
                ("####", "title"),
                ("#####", "title"),
                ("######", "title"),
            ]
        )

        chunks = splitter.split_text(content)

        return chunks

    def get_retriever(self, project_name: str, project_id: int = None, k: int = 3):
        """
        Get retriever for a specific project, optionally filtering by project_id
        """
        collection_name = project_name.lower().replace(" ", "_")
        vectorstore = self.load_vectordb(collection_name)
        
        search_kwargs = {"k": k}
        if project_id is not None:
            # Get all knowledge entries for this project to build a filter
            search_kwargs["filter"] = {
                "knowledge_id": {"$in": self._get_knowledge_ids_for_project(project_id)}
            }
        
        retriever = vectorstore.as_retriever(search_kwargs=search_kwargs)
        return retriever

    def load_vectordb(self, collection_name: str) -> Chroma:
        """
        Mendapatkan atau membuat collection dari server ChromaDB
        dan membungkusnya dengan objek Langchain Chroma.
        """
        langchain_chroma = Chroma(
            client=self.chroma_client,
            collection_name=collection_name,
            embedding_function=self.embedding_function,
        )
        return langchain_chroma

knowledge_service = KnowledgeService()
