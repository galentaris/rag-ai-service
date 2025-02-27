import os
import shutil

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CHROMA_PATH = os.path.join(BASE_DIR, "chromadb")
shutil.rmtree(CHROMA_PATH)