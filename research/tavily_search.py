
from langchain_tavily import TavilySearch

from config import TAVILY_API_KEY, MAX_SEARCH_RESULTS


def search_web(query):
    if not TAVILY_API_KEY:
        raise ValueError("TAVILY_API_KEY is not configured.")

    if not query or not str(query).strip():
        raise ValueError("Search query cannot be empty.")

    search_tool = TavilySearch(
        api_key=TAVILY_API_KEY,
        max_results=MAX_SEARCH_RESULTS,
        search_depth="basic",
        include_raw_content="markdown",
        include_answer=False
    )

    return search_tool.invoke({
        "query": str(query).strip()
    })
