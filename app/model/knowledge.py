from datetime import datetime
from sqlalchemy import Boolean, Column, ForeignKey, Integer, String, Text
from database_postgre import Base

class Knowledge(Base):
    __tablename__ = "knowledge"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, index=True)
    text = Column(Text)
    file_path = Column(String)
    project_id = Column(Integer, ForeignKey("project.id"))
    type = Column(String)
    created_by = Column(String)
    created_at = Column(String, default=datetime.now().isoformat())
    updated_at = Column(String, default=datetime.now().isoformat())
    deleted = Column(Boolean, default=False)