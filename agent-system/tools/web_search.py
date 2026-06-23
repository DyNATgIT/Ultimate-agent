"""
Web search tool using DuckDuckGo (free, no API key needed)
"""
from typing import Any, Dict, List
from .base import Tool, ToolResult


class WebSearchTool(Tool):
    """Search the web for information"""
    
    @property
    def name(self) -> str:
        return "web_search"
    
    @property
    def description(self) -> str:
        return """Search the web for current information. Returns relevant results with titles, URLs, and content snippets.
Use when you need facts, recent events, or information beyond your training data.
Do NOT use for code examples or documentation - use web_fetch instead."""
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "The search query"
                },
                "max_results": {
                    "type": "integer",
                    "description": "Maximum number of results to return (default: 5)",
                    "default": 5
                }
            },
            "required": ["query"]
        }
    
    async def execute(self, query: str, max_results: int = 5, **kwargs) -> ToolResult:
        try:
            from duckduckgo_search import DDGS
            
            results = []
            with DDGS() as ddgs:
                for i, r in enumerate(ddgs.text(query, max_results=max_results)):
                    results.append({
                        "title": r.get("title", ""),
                        "url": r.get("href", ""),
                        "snippet": r.get("body", "")
                    })
            
            if not results:
                return ToolResult(
                    success=True,
                    output="No results found for your query."
                )
            
            # Format results
            formatted = []
            for i, r in enumerate(results, 1):
                formatted.append(
                    f"{i}. **{r['title']}**\n"
                    f"   URL: {r['url']}\n"
                    f"   {r['snippet']}\n"
                )
            
            return ToolResult(
                success=True,
                output="\n".join(formatted),
                metadata={"results": results}
            )
            
        except ImportError:
            return ToolResult(
                success=False,
                output="",
                error="duckduckgo-search package not installed. Run: pip install duckduckgo-search"
            )
        except Exception as e:
            return ToolResult(
                success=False,
                output="",
                error=f"Search failed: {str(e)}"
            )
