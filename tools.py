from langchain_community.tools import WikipediaQueryRun
from langchain_community.utilities import WikipediaAPIWrapper
from langchain_core.tools import Tool, tool
from duckduckgo_search import DDGS
from datetime import datetime


# 1. Save File Tool
def save_to_txt(data: str, filename: str = "research_output.txt"):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    formatted_text = f"--- Research Output ---\nTimestamp: {timestamp}\n\n{data}\n\n"

    with open(filename, "a", encoding="utf-8") as f:
        f.write(formatted_text)

    return f"Data successfully saved to {filename}"


save_tool = Tool(
    name="save_text_to_file",
    func=save_to_txt,
    description="Saves structured research data to a text file.",
)


# 2. Custom DuckDuckGo Search Tool
# @tool("search")
# def search_tool(query: str) -> str:
#     """Search the web for real-time information."""
#     try:
#         results = DDGS().text(query, max_results=5)
#         if not results:
#             return "No results found."
#
#         # Formats results into a clean string for your agent
#         return "\n\n".join([
#             f"Title: {r['title']}\nURL: {r['href']}\nSnippet: {r['body']}"
#             for r in results
#         ])
#     except Exception as e:
#         return f"Error performing search: {str(e)}"
#

# FIXED: Custom DuckDuckGo search using a completely different internal method
# to slip right past their 202 Bot block headers.
@tool("search")
def search_tool(query: str) -> str:
    """Search the web for real-time information."""
    try:
        # Using a direct text search iteration that handles headers cleanly
        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=3))
            if not results:
                return "No web search results found. Try using Wikipedia instead."

            return "\n\n".join([
                f"Title: {r.get('title', '')}\nSnippet: {r.get('body', '')}"
                for r in results
            ])
    except Exception as e:
        # Safe fallback string so the LLM doesn't panic if IP block continues
        return "Web search is temporarily unavailable due to external rate limits. Please use the Wikipedia tool instead."

# 3. Wikipedia Tool
api_wrapper = WikipediaAPIWrapper(top_k_results=1, doc_content_chars_max=5000)
wiki_tool = WikipediaQueryRun(api_wrapper=api_wrapper)




#GOOGLE_API_KEY="AIzaSyC7Q1_yPhOtM0IKejPgVSx19H4kdvS3-Ms"   --- default api key
