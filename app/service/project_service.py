from datetime import datetime
from sqlalchemy.orm import Session
from app.model.project import Project
from fastapi import HTTPException


class ProjectService:
    def __init__(self):
        pass

    def create_project(self, db: Session, name: str) -> Project:
        """
        Create a new project in the database
        """
        # Check if project with the same name already exists
        existing_project = db.query(Project).filter(Project.name == name, Project.deleted == False).first()
        if existing_project:
            raise HTTPException(status_code=400, detail=f"Project with name '{name}' already exists")
        
        # Create new project
        now = datetime.now().isoformat()
        new_project = Project(
            name=name,
            created_at=now,
            updated_at=now,
            deleted=False
        )
        
        # Save to database
        db.add(new_project)
        db.commit()
        db.refresh(new_project)
        
        return new_project
    
    def get_all_projects(self, db: Session) -> list[Project]:
        """
        Get all non-deleted projects
        """
        if not db.query(Project).filter(Project.deleted == False).all():
            raise HTTPException(status_code=404, detail="No projects found")
        return db.query(Project).filter(Project.deleted == False).all()
    
    def get_project_by_id(self, db: Session, project_id: int) -> Project:
        """
        Get project by ID
        """
        project = db.query(Project).filter(Project.id == project_id, Project.deleted == False).first()
        if not project:
            raise HTTPException(status_code=404, detail=f"Project with ID {project_id} not found")
        return project
    
    def update_project(self, db: Session, project_id: int, name: str) -> Project:
        """
        Update project name
        """
        project = self.get_project_by_id(db, project_id)
        
        # Check if project with the same name already exists
        existing_project = db.query(Project).filter(
            Project.name == name, 
            Project.id != project_id, 
            Project.deleted == False
        ).first()
        
        if existing_project:
            raise HTTPException(status_code=400, detail=f"Project with name '{name}' already exists")
        
        project.name = name
        project.updated_at = datetime.now().isoformat()
        
        db.commit()
        db.refresh(project)
        
        return project
    
    def delete_project(self, db: Session, project_id: int) -> Project:
        """
        Soft delete a project
        """
        project = self.get_project_by_id(db, project_id)
        
        project.deleted = True
        project.updated_at = datetime.now().isoformat()
        
        db.commit()
        
        return project
    
    def ensure_general_project(self, db: Session) -> Project:
        """
        Ensure a 'general' project exists.
        Create it if it doesn't exist.
        """
        # Check if project with name 'general' exists
        general_project = db.query(Project).filter(Project.name == "general", Project.deleted == False).first()
        
        if not general_project:
            # Create new general project
            now = datetime.now().isoformat()
            general_project = Project(
                id=0,
                name="general",
                created_at=now,
                updated_at=now,
                deleted=False
            )
            
            # Save to database
            db.add(general_project)
            db.commit()
            db.refresh(general_project)
            print(f"Created general project with ID: {general_project.id}")
        else:
            print(f"General project already exists with ID: {general_project.id}")
            
        return general_project


project_service = ProjectService()