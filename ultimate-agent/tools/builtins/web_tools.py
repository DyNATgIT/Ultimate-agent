"""
Web tools - Search and fetch
"""
import httpx
from typing import Any, Dict
from ..base import Tool, ToolResult


class WebSearchTool(Tool):
    """Search the web using DuckDuckGo"""
    
    @property
    def name(self) -> str:
        return "web_search"
    
    @property
    def description(self) -> str:
        return "Search the web for current information. Returns titles, URLs, and snippets."
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search query"},
                "max_results": {"type": "integer", "description": "Max results (default 5)", "default": 5}
            },
            "required": ["query"]
        }
    
    async def execute(self, query: str, max_results: int = 5, **kwargs) -> ToolResult:
        try:
            from duckduckgo_search import DDGS
            
            results = []
            with DDGS() as ddgs:
                for r in ddgs.text(query, max_results=max_results):
                    results.append(f"**{r['title']}**\n{r['href']}\n{r['body']}\n")
            
            return ToolResult(True, "\n".join(results) or "No results found")
        except ImportError:
            return ToolResult(False, "", "Install: pip install duckduckgo-search")
        except Exception as e:
            return ToolResult(False, "", str(e))


class WebFetchTool(Tool):
    """Fetch web page content"""
    
    @property
    def name(self) -> str:
        return "web_fetch"
    
    @property
    def description(self) -> str:
        return "Fetch and read content from a URL. Returns text content."
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "URL to fetch"}
            },
            "required": ["url"]
        }
    
    async def execute(self, url: str, **kwargs) -> ToolResult:
        try:
            async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
                response = await client.get(url)
                response.raise_for_status()
                
                content = response.text
                
                # Simple HTML to text
                if "html" in response.headers.get("content-type", ""):
                    import re
                    content = re.sub(r'<script[^>]*>.*?</script>', '', content, flags=re.DOTALL)
                    content = re.sub(r'<style[^>]*>.*?</style>', '', content, flags=re.DOTALL)
                    content = re.sub(r'<[^>]+>', ' ', content)
                    content = re.sub(r'\s+', ' ', content)
                
                if len(content) > 20000:
                    content = content[:20000] + "\n\n... (truncated)"
                
                return ToolResult(True, content)
        except Exception as e:
            return ToolResult(False, "", str(e))
