from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.ext.declarative import declarative_base
import os

host = os.getenv("DB_HOST", "db_postgres")
port = os.getenv("DB_PORT", "5432")
database = os.getenv("DB_DATABASE", "postgres")
username = os.getenv("DB_USERNAME", "postgres")
password = os.getenv("DB_PASSWORD", "postgres")

engine = create_engine(f"postgresql://{username}:{password}@{host}:{port}/{database}")

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
