# Chatbot and RAG Service

## Installation

### 1. Clone the repository:
```sh
git clone <repository-url>
cd <repository-directory>
```

### 2. Create Virtual Environment:
```sh
python -m venv fastapi-env
```

### 3. Run The Venv:
```sh
.\fastapi-env\Scripts\activate # On Windows
source fastapi-env/bin/activate # On Mac
```

### 4. Install Dependencies:
```sh
pip install -r requirements.txt
```

## Running the Service

### 1. Start FastAPI Server:
```sh
uvicorn app.main:app --reload
```

### 2. The Service will be available at `http://127.0.0.1:8000`

### 3. To Test The API: `http://127.0.0.1:8000/docs`

