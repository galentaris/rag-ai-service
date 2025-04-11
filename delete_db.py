import os
import shutil

def delete_db():
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    CHROMA_PATH = os.path.join(BASE_DIR, "chromadb")
    shutil.rmtree(CHROMA_PATH)