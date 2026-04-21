from langchain.tools import tool
from tavily import TavilyClient
import os
TAVILY_API_KEY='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'

client = TavilyClient(api_key=TAVILY_API_KEY)

@tool
def web_search(query: str, max_results: int = 5) -> str:
    """
    Search the web for up-to-date medical or general information.

    Args:
        query: Search query
        max_results: Number of results to return
    """
    response = client.search(query=query, max_results=max_results)

    results = []
    for r in response.get("results", []):
        results.append(f"- {r['title']}: {r['content']}")

    return "\n".join(results) if results else "No results found."
