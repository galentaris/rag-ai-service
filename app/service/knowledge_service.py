from datetime import datetime
import uuid
import os

from fastapi import Depends, HTTPException
from sqlalchemy.orm import Session
from langchain_text_splitters import MarkdownHeaderTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import Chroma
from app.model.knowledge import Knowledge
from app.model.project import Project
from app.service.project_service import project_service
from database_postgre import get_db
from delete_db import delete_db

CHROMA_PATH = os.getenv("CHROMA_PATH", "chromadb")
UPLOADS = os.getenv("UPLOADS", "uploads")


class KnowledgeService:
    def __init__(self):
        pass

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
    
    def _get_knowledge_ids_for_project(self, project_id: int,  db: Session = Depends(get_db)):
        """
        Helper method to get all knowledge IDs for a specific project
        """
        
        try:
            knowledge_entries = db.query(Knowledge.id).filter(
                Knowledge.project_id == project_id,
                Knowledge.deleted == False
            ).all()
            
            # Extract IDs from query results
            knowledge_ids = [entry.id for entry in knowledge_entries]
            return knowledge_ids
        finally:
            print()

    def load_vectordb(self, collection_name):
        """
        Load ChromaDB
        """
        vectorstore = Chroma(
            collection_name=collection_name,
            embedding_function=OpenAIEmbeddings(),
            persist_directory=CHROMA_PATH,
        )

        return vectorstore

    def save_file(self, file, data, project_id):
        """
        Save uploaded file to project directory
        """
        project_dir = os.path.join(UPLOADS, str(project_id))
        if not os.path.exists(UPLOADS):
            os.makedirs(project_dir, exist_ok=True)

        file_path = os.path.join(project_dir, f"{uuid.uuid4()}_{file.filename}")

        with open(file_path, "wb") as buffer:
            buffer.write(data)

        return file_path
    
    def delete_file(self, file_path):
        """
        Delete file from filesystem
        """
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
                return True
            return False
        except Exception as e:
            print(f"Error deleting file {file_path}: {str(e)}")
            return False

    # -----------------------------------Logika Endpoint-------------------------------------#

    def initiate_chromadb(self, db: Session):
        """
        Initialize ChromaDB
        """
        try:
            project_service.ensure_general_project(db)
        except Exception as e:
            print(f"Error creating general project: {str(e)}")

        if os.path.exists(CHROMA_PATH):
            delete_db()

        elif not os.path.exists(CHROMA_PATH):
            os.makedirs(CHROMA_PATH, exist_ok=True)

        vectorstore = self.load_vectordb("general")
        return vectorstore

    def add_knowledge(
        self,
        db: Session,
        file,
        project_id,
        created_by,
        data,
    ):
        """
        Add new knowledge to PostgreSQL database and ChromaDB
        """
        project = project_service.get_project_by_id(db, project_id)
        collection_name = project.name.lower().replace(" ", "_")

        vectorstore = self.load_vectordb(collection_name)

        # Determine title use filename
        title = os.path.basename(file.filename)
        full_content = data.decode("utf-8")

        file_path = knowledge_service.save_file(file, data, project_id)
        chunks = knowledge_service.parse_markdown(full_content)

        now = datetime.now().isoformat()

        knowledge = Knowledge(
            title=title,
            text=full_content,
            file_path=file_path,
            project_id=project_id,
            type="md",
            created_by=created_by,
            created_at=now,
            updated_at=now,
            deleted=False,
        )

        db.add(knowledge)
        db.flush()

        # Now add knowledge_id to metadata of all chunks
        for chunk in chunks:
            chunk.metadata["knowledge_id"] = knowledge.id

        # Commit to PostgreSQL
        db.commit()

        # Add all chunks to ChromaDB
        vectorstore.add_documents(documents=chunks)

        return {
            "saved_id": knowledge.id,
            "collection": collection_name,
            "chunks_count": len(chunks),
        }

    def get_all_knowledge(self, db: Session, project_id: int = None):
        """Get all knowledge from PostgreSQL database"""
        query = db.query(Knowledge).filter(Knowledge.deleted == False)

        if project_id is not None:
            query = query.filter(Knowledge.project_id == project_id)

        return query.all()

    def get_collection_documents(self, db: Session, project_id: int):
        """Get all documents from a specific collection"""
        try:
            project = project_service.get_project_by_id(db, project_id)
            collection_name = project.name.lower().replace(" ", "_")

            vectorstore = self.load_vectordb(collection_name)
            results = vectorstore.get()

            if not results["documents"]:
                return {"documents": [], "metadatas": []}

            return results
        except Exception as e:
            raise HTTPException(
                status_code=500, detail=f"Error retrieving documents: {str(e)}"
            )

    def update_knowledge(
        self,
        db: Session,
        knowledge_id: int,
        file,
        data,
    ):
        """
        Update existing knowledge in PostgreSQL database and ChromaDB
        """
        # Get existing knowledge
        knowledge = db.query(Knowledge).filter(Knowledge.id == knowledge_id, Knowledge.deleted == False).first()
        if not knowledge:
            raise HTTPException(status_code=404, detail=f"Knowledge with ID {knowledge_id} not found")
        
        # Get project info
        project = project_service.get_project_by_id(db, knowledge.project_id)
        collection_name = project.name.lower().replace(" ", "_")
        
        # Save old file path for deletion later
        old_file_path = knowledge.file_path

        # Load vectorstore
        vectorstore = self.load_vectordb(collection_name)
        
        # Get existing document IDs from ChromaDB that match this knowledge_id
        try:
            results = vectorstore.get()
            doc_ids_to_delete = []
            
            for i, metadata in enumerate(results.get("metadatas", [])):
                if metadata and metadata.get("knowledge_id") == knowledge_id:
                    doc_ids_to_delete.append(results["ids"][i])
            
            # Delete existing chunks from ChromaDB
            if doc_ids_to_delete:
                vectorstore.delete(doc_ids_to_delete)
        except Exception as e:
            print(f"Error deleting existing chunks: {str(e)}")
        
        # Process new data
        title = os.path.basename(file.filename)
        full_content = data.decode("utf-8")
        
        # Save file (overwrite if same name, create new if different)
        file_path = knowledge_service.save_file(file, data, knowledge.project_id)
        chunks = knowledge_service.parse_markdown(full_content)
        
        now = datetime.now().isoformat()
        
        # Update knowledge in database
        knowledge.title = title
        knowledge.text = full_content
        knowledge.file_path = file_path
        knowledge.updated_at = now
        
        # Add knowledge_id to metadata of all chunks
        for chunk in chunks:
            chunk.metadata["knowledge_id"] = knowledge.id
        
        # Commit changes to database
        db.commit()
        
        # Add new chunks to ChromaDB
        vectorstore.add_documents(documents=chunks)

        # Delete old file after successful update
        if old_file_path and old_file_path != file_path:
            self.delete_file(old_file_path)
        
        return {
            "updated_id": knowledge.id,
            "collection": collection_name,
            "chunks_count": len(chunks),
        }

    def delete_knowledge(
        self,
        db: Session,
        knowledge_id: int,
    ):
        """
        Delete knowledge from PostgreSQL database (soft delete) and ChromaDB (hard delete)
        """
        # Get existing knowledge
        knowledge = db.query(Knowledge).filter(Knowledge.id == knowledge_id, Knowledge.deleted == False).first()
        if not knowledge:
            raise HTTPException(status_code=404, detail=f"Knowledge with ID {knowledge_id} not found")
        
        # Get project info
        project = project_service.get_project_by_id(db, knowledge.project_id)
        collection_name = project.name.lower().replace(" ", "_")

        # Save file path for deletion
        file_path = knowledge.file_path
        
        # Load vectorstore
        vectorstore = self.load_vectordb(collection_name)
        
        # Get existing document IDs from ChromaDB that match this knowledge_id
        try:
            results = vectorstore.get()
            doc_ids_to_delete = []
            
            for i, metadata in enumerate(results.get("metadatas", [])):
                if metadata and metadata.get("knowledge_id") == knowledge_id:
                    doc_ids_to_delete.append(results["ids"][i])
            
            # Delete chunks from ChromaDB
            if doc_ids_to_delete:
                vectorstore.delete(doc_ids_to_delete)
        except Exception as e:
            print(f"Error deleting chunks from ChromaDB: {str(e)}")
        
        # Soft delete in PostgreSQL
        knowledge.deleted = True
        knowledge.updated_at = datetime.now().isoformat()
        
        # Commit changes
        db.commit()

        if file_path:
            self.delete_file(file_path)
        
        return {
            "deleted_id": knowledge.id,
            "collection": collection_name,
        }

knowledge_service = KnowledgeService()
