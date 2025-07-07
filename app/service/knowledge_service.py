import os

# import chromadb
from langchain_text_splitters import MarkdownHeaderTextSplitter
from langchain_openai import OpenAIEmbeddings
# from langchain_community.vectorstores import Chroma
from langchain_qdrant import Qdrant 
from qdrant_client import QdrantClient, models
from fastapi import HTTPException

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
        
        # Add header title to the content of each chunk
        for chunk in chunks:
            if "title" in chunk.metadata and chunk.metadata["title"]:
                header_text = chunk.metadata["title"]
                chunk.page_content = f"{header_text}\n\n{chunk.page_content}"
                print(f"Added header '{header_text}' to chunk content")
                
        return chunks

    def get_retriever(self, project_id: int = None, k: int = 3):
        """
        Get retriever for a specific project, optionally filtering by project_id
        """
        collection_name = str(project_id)
        vectorstore = self.load_vectordb(collection_name)

        retriever = vectorstore.as_retriever(
            search_type="similarity_score_threshold",
            search_kwargs={
                'k': k,
                'score_threshold': 0.7 
            }
        )

        return retriever

    def load_vectordb(self, collection_name: int) -> Qdrant:
        """
        Mendapatkan atau membuat collection dari server Qdrant
        dan membungkusnya dengan objek Langchain Qdrant.
        """
        try:
            # Coba dapatkan informasi tentang collection
            collection_name = str(collection_name) 
            self.qdrant_client.get_collection(collection_name=collection_name)
            print(f"Collection '{collection_name}' sudah ada.")
        except Exception:
            # Jika gagal (karena tidak ada), buat collection baru
            collection_name = str(collection_name)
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
        
    def read_document_content(self, file_path=None, content=None):
        """
        Read document content from a file path or directly from content
        """
        if file_path:
            base_dir = "/laravel_storage"
            
            possible_paths = [
                os.path.join(base_dir, file_path),
                os.path.join(base_dir, "private", file_path)
            ]
            
            full_path = None
            for path in possible_paths:
                print(f"Attempting to find file at: {path}")
                if os.path.exists(path):
                    full_path = path
                    print(f"SUCCESS: File found at {full_path}")
                    break 
            
            if not full_path:
                print(f"CRITICAL: File could not be found in any of the possible locations for payload path '{file_path}'")
                raise HTTPException(status_code=404, detail="File not found on shared volume.")

            try:
                with open(full_path, 'r', encoding='utf-8') as f:
                    return f.read()
            except Exception as read_e:
                print(f"ERROR: Found file at {full_path} but failed to read it. Error: {read_e}")
                raise HTTPException(status_code=500, detail=f"File found but could not be read. Error: {read_e}")
        
        elif content:
            return content
        else:
            raise HTTPException(status_code=400, detail="No content or file path provided.")
            
    def delete_knowledge_chunks(self, collection_name, knowledge_id):
        """
        Delete knowledge chunks from a collection
        """
        collection_name = str(collection_name)
        self.qdrant_client.delete(
            collection_name=collection_name,
            points_selector=models.FilterSelector(
                filter=models.Filter(
                    must=[
                        models.FieldCondition(
                            key="metadata.knowledge_id",
                            match=models.MatchValue(value=knowledge_id)
                        )
                    ]
                )
            )
        )
        
    def process_knowledge(self, knowledge_id, title, content, project_id, type_name):
        """
        Process knowledge and add to vector database
        """
        collection_name = str(project_id)

        # Load or create vectorstore
        vectorstore = self.load_vectordb(collection_name)
        
        # Delete existing chunks for this knowledge_id if they exist
        self.delete_knowledge_chunks(collection_name, knowledge_id)
        
        # Parse and chunk the document
        chunks = self.parse_markdown(content)
        
        # Add metadata to chunks
        for chunk in chunks:
            chunk.metadata["knowledge_id"] = knowledge_id
            chunk.metadata["type"] = type_name
            chunk.metadata["title"] = title
            
        # Add documents to vector store
        vectorstore.add_documents(documents=chunks)
        
        return chunks
        
    def distribute_general_knowledge(self, chunks, knowledge_id, original_collection):
        """
        Distribute general knowledge to all collections
        """
        additional_collections = 0
        
        # Get all collections
        collections_response = self.qdrant_client.get_collections()
        all_collections = [collection.name for collection in collections_response.collections]
        
        # Add to each collection (except the original one)
        for other_collection in all_collections:
            if other_collection != original_collection:
                try:
                    print(f"Adding general knowledge to collection: {other_collection}")
                    
                    # Delete any existing chunks with the same knowledge_id in this collection
                    self.delete_knowledge_chunks(other_collection, knowledge_id)
                    
                    # Add documents to this collection
                    other_vectorstore = self.load_vectordb(other_collection)
                    other_vectorstore.add_documents(documents=chunks)
                    additional_collections += 1
                    print(f"Successfully added to collection: {other_collection}")
                except Exception as e:
                    print(f"Error adding general knowledge to collection {other_collection}: {str(e)}")
                    # Continue with other collections even if one fails
        
        return additional_collections

knowledge_service = KnowledgeService()
