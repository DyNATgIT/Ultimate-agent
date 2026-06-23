"""
Web fetch tool - Fetch content from URLs
"""
import httpx
from typing import Any, Dict
from .base import Tool, ToolResult


class WebFetchTool(Tool):
    """Fetch and read content from a URL"""
    
    @property
    def name(self) -> str:
        return "web_fetch"
    
    @property
    def description(self) -> str:
        return """Fetch the text content of a web page. Returns the page content as markdown.
Use this to read documentation, articles, or any web page.
Maximum 50KB of content is returned."""
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "url": {
                    "type": "string",
                    "description": "The URL to fetch"
                },
                "max_length": {
                    "type": "integer",
                    "description": "Maximum content length in characters (default: 50000)",
                    "default": 50000
                }
            },
            "required": ["url"]
        }
    
    async def execute(self, url: str, max_length: int = 50000, **kwargs) -> ToolResult:
        try:
            async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
                response = await client.get(url)
                response.raise_for_status()
                
                content = response.text
                
                # Simple HTML to text conversion
                content_type = response.headers.get("content-type", "")
                if "html" in content_type:
                    content = self._html_to_text(content)
                
                # Truncate if too long
                if len(content) > max_length:
                    content = content[:max_length] + "\n\n... (content truncated)"
                
                return ToolResult(
                    success=True,
                    output=content,
                    metadata={"url": url, "status_code": response.status_code}
                )
                
        except httpx.HTTPError as e:
            return ToolResult(
                success=False,
                output="",
                error=f"HTTP error: {str(e)}"
            )
        except Exception as e:
            return ToolResult(
                success=False,
                output="",
                error=f"Failed to fetch URL: {str(e)}"
            )
    
    def _html_to_text(self, html: str) -> str:
        """Simple HTML to text conversion"""
        import re
        
        # Remove script and style elements
        html = re.sub(r'<script[^>]*>.*?</script>', '', html, flags=re.DOTALL)
        html = re.sub(r'<style[^>]*>.*?</style>', '', html, flags=re.DOTALL)
        
        # Remove HTML tags
        html = re.sub(r'<[^>]+>', ' ', html)
        
        # Clean up whitespace
        html = re.sub(r'\s+', ' ', html)
        html = re.sub(r'\n\s*\n', '\n\n', html)
        
        return html.strip()
