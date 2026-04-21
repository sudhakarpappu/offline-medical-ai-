from langgraph.graph import StateGraph
from langchain_ollama import ChatOllama
from .state import MedicalState
from tools.web_search import web_search

#from graph.state import MedicalState
from tools.pdf_tool import read_medical_pdf
from tools.speech_to_text import transcribe_audio
from tools.text_to_speech import speak_text
from tools.memory import search_medical_history

# Local LLM
llm = ChatOllama(model="mistral", temperature=0.2)

# Register tools
tools = [
    read_medical_pdf,
    search_medical_history,
    web_search,          # ✅ Tavily added
    speak_text
]


llm_with_tools = llm.bind_tools(tools)


from langchain_core.messages import ToolMessage

SYSTEM_PROMPT = """
You are an offline medical assistant.

Rules:
- Prefer local tools such as PDF processing and medical history first.
- Use web_search ONLY if the information is not available locally.
- Never provide diagnosis, prescriptions, or medication dosage.
- For emergency symptoms (e.g., chest pain), advise immediate medical attention.
"""

def assistant_node(state: MedicalState):
    # Prepare messages with system rules
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": state["input"]}
    ]

    result = llm_with_tools.invoke(messages)

    # If the LLM wants to call a tool
    if hasattr(result, "tool_calls") and result.tool_calls:
        tool_outputs = []

        for call in result.tool_calls:
            tool = {t.name: t for t in tools}[call["name"]]
            output = tool.invoke(call["args"])

            tool_outputs.append(
                ToolMessage(
                    tool_call_id=call["id"],
                    content=output
                )
            )

        # Send tool results back to the LLM
        final = llm_with_tools.invoke(
            [result] + tool_outputs
        )
        state["response"] = final.content

    else:
        state["response"] = result.content

    return state

# Build graph
graph = StateGraph(MedicalState)
graph.add_node("assistant", assistant_node)
graph.set_entry_point("assistant")
graph.set_finish_point("assistant")

medical_graph = graph.compile()
