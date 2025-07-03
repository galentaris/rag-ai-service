import os

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain.prompts import PromptTemplate
from langchain_core.runnables import RunnableLambda
from app.service.knowledge_service import knowledge_service
from langchain_core.runnables import RunnableLambda, RunnableBranch, RunnablePassthrough
from langchain_core.output_parsers import StrOutputParser

load_dotenv()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

NO_CONTEXT_ANSWER = (
    "Mohon maaf, saya tidak dapat menemukan informasi yang relevan dengan pertanyaan Anda di dalam basis data pengetahuan saya. "
    "Silakan coba pertanyaan lain atau hubungi tim dukungan kami untuk bantuan lebih lanjut."
)

# Fungsi untuk melakukan debugging pada Prompt
def debug_context(inputs):
    # Hanya print jika 'context' ada dan tidak kosong
    if inputs.get("context"):
        print("\n🔍 [DEBUG] Context yang dikirim ke LLM:\n")
        # Context dari retriever adalah list of Documents, kita format agar mudah dibaca
        formatted_context = "\n---\n".join([doc.page_content for doc in inputs["context"]])
        print(formatted_context)
        print("\n--------------------------------------\n")
    return inputs

# Fungsi untuk memformat konteks dari list of Documents menjadi satu string
def format_context(docs):
    return "\n\n".join(doc.page_content for doc in docs)

# Fungsi untuk mengambil chain
def get_chain(project_id: int):
    llm_gpt4 = ChatOpenAI(api_key=OPENAI_API_KEY, model="gpt-4o")
    
    system_prompt = """
                    Anda adalah asisten untuk tugas menjawab pertanyaan mengenai Teramedik CE. 
                    Gunakan potongan konteks yang diambil berikut untuk menjawab pertanyaan. 
                    Jawab selengkap mungkin. Berikan jawaban yang terperinci. 
                    Jika Anda tidak tahu jawabannya, Tolong katakan bahwa Anda tidak tahu.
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
    retriever = knowledge_service.get_retriever(project_id)

    rag_chain = (
        RunnablePassthrough.assign(
            context=(lambda x: x["question"]) | retriever
        )
        | RunnableLambda(debug_context)
    )

    # Rantai yang akan dieksekusi jika ADA konteks
    chain_with_context = (
        RunnablePassthrough.assign(
            context=(lambda x: format_context(x["context"]))
        )
        | prompt
        | llm_gpt4
        | StrOutputParser()
    )

    full_chain = rag_chain | RunnableBranch(
        (lambda x: not x["context"], lambda x: NO_CONTEXT_ANSWER),
        chain_with_context,
    )

    return full_chain