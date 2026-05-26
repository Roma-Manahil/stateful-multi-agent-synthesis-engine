import os
from dotenv import load_dotenv
from pydantic import BaseModel
from langchain_groq import ChatGroq
from langchain_community.utilities import WikipediaAPIWrapper

load_dotenv()


# 1. Define our target data schema
class ResearchResponse(BaseModel):
    topic: str
    summary: str
    sources: list[str]
    tools_used: list[str]


print("Initializing Llama 4 Scout on Groq...")
# 2. Initialize the model securely
llm = ChatGroq(
    model="meta-llama/llama-4-scout-17b-16e-instruct",
    temperature=0,
    groq_api_key=os.getenv("GROQ_API_KEY")
)

# 3. Prompt user for research topic
query = input("\nWhat can i help you research? ")

print(f"\n[Agent Action] Querying Wikipedia for: '{query}'...")
try:
    # Use a solid character max window to make sure we don't truncate mid-sentence
    wiki = WikipediaAPIWrapper(top_k_results=1, doc_content_chars_max=3000)
    raw_research_data = wiki.run(query)
    sources_used = ["Wikipedia API Portal"]
    tools_tracker = ["wikipedia_tool"]
    print("[Agent Action] Raw text data successfully retrieved.")
except Exception as e:
    raw_research_data = f"Could not pull data from Wikipedia safely. Error: {e}"
    sources_used = ["None"]
    tools_tracker = ["none"]

# 4. Use LangChain's native structure compiler to turn plain text into Pydantic
print("\n[Agent Action] Compiling and structuring final report into schema...")
structured_llm = llm.with_structured_output(ResearchResponse)

try:
    # Pass the data directly into the model's structural encoder
    structured_response = structured_llm.invoke(
        f"Analyze this raw research text and map it directly into the target schema object fields. Topic: {query}. Data: {raw_research_data}"
    )

    # 5. Output the gorgeous clean report
    print("\n==========================================")
    print("✨ SUCCESSFUL AGENT RESEARCH REPORT ✨")
    print("==========================================")
    print(f"Topic:      {structured_response.topic}")
    print(f"Summary:    {structured_response.summary}")
    print(f"Sources:    {', '.join(sources_used)}")
    print(f"Tools Used: {', '.join(tools_tracker)}")
    print("==========================================")

    # Automatically output a text file as requested in your original specification
    try:
        with open("research_output.txt", "a", encoding="utf-8") as f:
            f.write(
                f"--- Research Output ---\nTopic: {structured_response.topic}\nSummary: {structured_response.summary}\n\n")
        print("\n[System] Report successfully appended to research_output.txt")
    except:
        pass

except Exception as e:
    print("\nExtraction / Structuring error encountered:", e)
    print("Raw Recovered text payload was:", raw_research_data)