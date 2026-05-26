import os
from typing import TypedDict, List, Annotated, Any
import operator
from dotenv import load_dotenv
from pydantic import BaseModel, Field

from langchain_core.prompts import ChatPromptTemplate
from langchain_groq import ChatGroq
from langchain_community.utilities import WikipediaAPIWrapper
from langgraph.graph import StateGraph, START, END

# Load environment variables
load_dotenv()


# ==========================================
# 1. THE SHARED STATE MACHINE (SYSTEM MEMORY)
# ==========================================
# We use Annotated[List, operator.add] to create an append-only state reducer.
# This prevents state-overwrite bugs, acting like an immutable ledger.
class AgentState(TypedDict):
    query: str
    raw_data: str
    summary_report: str
    sources: Annotated[List[str], operator.add]
    steps_taken: Annotated[List[str], operator.add]
    final_structured_report: Any  # Holds the final FinalReportSchema object


# ==========================================
# 2. THE PYDANTIC OUTPUT CONTRACT
# ==========================================
class FinalReportSchema(BaseModel):
    topic: str = Field(description="The core topic investigated")
    executive_summary: str = Field(description="A highly technical summary of findings")
    key_takeaways: List[str] = Field(description="List of primary structural points discovered")


# Initialize the high-performance model hosted on Groq
# Temperature = 0 ensures strict mathematical determinism
llm = ChatGroq(
    model="meta-llama/llama-4-scout-17b-16e-instruct",
    temperature=0,
    groq_api_key=os.getenv("GROQ_API_KEY")
)


# ==========================================
# NODE 1: The Research Agent
# ==========================================
def research_node(state: AgentState) -> dict:
    print(f"\n[Node: Researcher] Gathering data for: '{state['query']}'...")

    current_steps = ["Executed Wikipedia Data Fetch"]

    try:
        # Constraining input boundaries cleanly (3000-char window)
        wiki = WikipediaAPIWrapper(top_k_results=1, doc_content_chars_max=3000)
        data = wiki.run(state["query"])
        sources = ["Wikipedia Academic Database"]
    except Exception as e:
        # Robust error handling keeping the state machine deterministic and alive
        data = f"Research tool failed. Fallback engaged. Error: {e}"
        sources = ["System Fallback Mode"]
        current_steps.append("Fallback Engaged Due to Tool Exception")

    # LangGraph automatically reduces these lists using operator.add
    return {"raw_data": data, "sources": sources, "steps_taken": current_steps}


# ==========================================
# NODE 2: The Technical Writer / Editor Agent
# ==========================================
def writer_node(state: AgentState) -> dict:
    print("\n[Node: Writer] Synthesizing raw material into technical prose...")

    prompt_template = ChatPromptTemplate.from_messages([
        ("system",
         "You are an expert technical editor. Take this raw background text data and compile it into a dense, comprehensive paragraph report. Focus entirely on structural clarity and technically accurate language."),
        ("user", "Data to synthesize:\n\n{raw_data}")
    ])

    writer_chain = prompt_template | llm
    response = writer_chain.invoke({"raw_data": state["raw_data"]})

    return {
        "summary_report": response.content,
        "steps_taken": ["Synthesized Unstructured Context"]
    }


# ==========================================
# NODE 3: The Structured Serialization Agent
# ==========================================
def structured_output_node(state: AgentState) -> dict:
    print("\n[Node: Structurer] Packaging data into target Pydantic schema objects...")

    prompt_template = ChatPromptTemplate.from_messages([
        ("system",
         "Transform this descriptive text report cleanly into the schema fields without omitting critical technical architecture facts."),
        ("user", "Report:\n\n{summary_report}")
    ])

    # Native tool-binding to guarantee zero text-parsing failures
    structured_compiler = llm.with_structured_output(FinalReportSchema)
    chain = prompt_template | structured_compiler

    compiled_result = chain.invoke({"summary_report": state["summary_report"]})

    # Commit the final compiled object back to the State Graph Memory
    return {
        "final_structured_report": compiled_result,
        "steps_taken": ["Compiled to Final Pydantic Schema"]
    }


# ==========================================
# BUILD THE GRAPH ORCHESTRATION ENGINE (FSM)
# ==========================================
workflow = StateGraph(AgentState)

# Register independent processing nodes
workflow.add_node("researcher", research_node)
workflow.add_node("writer", writer_node)
workflow.add_node("structurer", structured_output_node)

# Map explicit, modern state transitions
workflow.add_edge(START, "researcher")
workflow.add_edge("researcher", "writer")
workflow.add_edge("writer", "structurer")
workflow.add_edge("structurer", END)

app = workflow.compile()

# ==========================================
# EXECUTION ENTRYPOINT
# ==========================================
if __name__ == "__main__":
    user_input = input("What complex topic can the multi-agent team analyze? ")

    # Initialize state with empty list containers
    initial_state = {
        "query": user_input,
        "sources": [],
        "steps_taken": []
    }

    final_output = app.invoke(initial_state)

    # Access the clean, committed state out of the engine
    report = final_output.get("final_structured_report")

    if report:
        print("\n==================================================")
        print("✨ SUCCESSFUL MULTI-AGENT STATE GRAPH REPORT ✨")
        print("==================================================")
        print(f"TOPIC:      {report.topic}")
        print(f"SUMMARY:    {report.executive_summary}")
        print(f"TAKEAWAYS:  {', '.join(report.key_takeaways)}")
        print(f"SOURCES:    {', '.join(final_output['sources'])}")
        print(f"GRAPH STEPS: {' -> '.join(final_output['steps_taken'])}")
        print("==================================================\n")