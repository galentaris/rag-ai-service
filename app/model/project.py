import uuid
from datetime import datetime
from sqlalchemy import Boolean, Column, ForeignKey, Integer, String
from database_postgre import Base

class Project(Base):
    __tablename__ = "project"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)
    created_at = Column(String, default=datetime.now().isoformat())
    updated_at = Column(String, default=datetime.now().isoformat())
    deleted = Column(Boolean, default=False)
    
