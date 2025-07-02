import os

# import chromadb
from langchain_text_splitters import MarkdownHeaderTextSplitter
from langchain_openai import OpenAIEmbeddings
# from langchain_community.vectorstores import Chroma
from langchain_qdrant import Qdrant 
from qdrant_client import QdrantClient, models

class KnowledgeService:
    def __init__(self):
        qdrant_host = os.getenv("QDRANT_HOST", "localhost")
        qdrant_port = int(os.getenv("QDRANT_PORT", 6333))

        self.qdrant_client = QdrantClient(host=qdrant_host, port=qdrant_port)
        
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

    def load_vectordb(self, collection_name: str) -> Qdrant:
        """
        Mendapatkan atau membuat collection dari server Qdrant
        dan membungkusnya dengan objek Langchain Qdrant.
        """
        try:
            # Coba dapatkan informasi tentang collection
            self.qdrant_client.get_collection(collection_name=collection_name)
            print(f"Collection '{collection_name}' sudah ada.")
        except Exception:
            # Jika gagal (karena tidak ada), buat collection baru
            print(f"Collection '{collection_name}' tidak ditemukan. Membuat yang baru...")
            self.qdrant_client.recreate_collection(
                collection_name=collection_name,
                # Ukuran vektor untuk model OpenAI (text-embedding-ada-002) adalah 1536
                vectors_config=models.VectorParams(size=1536, distance=models.Distance.COSINE)
            )
            print(f"Collection '{collection_name}' berhasil dibuat.")

        langchain_qdrant = Qdrant(
            client=self.qdrant_client,
            collection_name=collection_name,
            embeddings=self.embedding_function,
        )
        return langchain_qdrant

knowledge_service = KnowledgeService()
