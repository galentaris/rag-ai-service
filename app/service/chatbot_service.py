import os

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain.prompts import PromptTemplate
from langchain_core.runnables import RunnableLambda
from app.service.knowledge_service import knowledge_service
from app.service.project_service import project_service
from sqlalchemy.orm import Session

load_dotenv()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

# Fungsi untuk melakukan debugging pada Prompt
def debug_context(inputs):
    print("\n🔍 [DEBUG] Context yang dikirim ke LLM:\n")
    print(inputs["context"])
    print("\n--------------------------------------\n")
    return inputs

# Fungsi untuk mengambil chain
def get_chain(db: Session, project_id: int):
    llm_gpt4 = ChatOpenAI(api_key=OPENAI_API_KEY, model="gpt-4o")
    
    # Get project name for retriever
    project = project_service.get_project_by_id(db, project_id)

    system_prompt = """
                    Anda adalah asisten untuk tugas menjawab pertanyaan mengenai Teramedik CE. 
                    Gunakan potongan konteks yang diambil berikut untuk menjawab pertanyaan. 
                    Jawab selengkap mungkin. Berikan jawaban yang terperinci. 
                    Jika Anda tidak tahu jawabannya, katakan bahwa Anda tidak tahu dan menyarankan untuk menghubungi agent real human.
                    Format jawaban dalam format penomoran jika memungkinkan.
                    Jawaban beserta ilustrasinya jika ada.

                    Berikut pertanyaannya:
                    {question}

                    Tolong jawab pertanyaan tersebut dengan menganalisis context dibawah ini:
                    {context}
                    """

    prompt = PromptTemplate(
        input_variables=["question", "context"],
        template=system_prompt,
    )

    # Get project-specific retriever
    retriever = knowledge_service.get_retriever(project.name, project_id=project_id)

    chain = (
        {
            "context": (lambda x: x["question"]) | retriever,
            "question": (lambda x: x["question"]) 
        }
        | RunnableLambda(debug_context)
        | prompt
        | llm_gpt4 
    )

    return chain