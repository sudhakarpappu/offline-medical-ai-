from langchain_ollama import ChatOllama

def get_llm():
    return ChatOllama(
        model="llama3.2:1b", # Or "phi4-mini"
        temperature=0,
        num_ctx=2048
    )