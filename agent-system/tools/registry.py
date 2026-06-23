"""
Tool registry - Manages available tools
"""
from typing import Dict, List, Optional, Type
from .base import Tool, ToolResult
from .bash import BashTool
from .file_ops import FileReadTool, FileWriteTool, FileEditTool, ListFilesTool
from .web_search import WebSearchTool
from .web_fetch import WebFetchTool
from .image_gen import ImageGenTool
from .ask_user import AskUserTool


class ToolRegistry:
    """Registry for managing tools"""
    
    def __init__(self, workspace_dir: str = None):
        self.workspace_dir = workspace_dir
        self._tools: Dict[str, Tool] = {}
        self._register_default_tools()
    
    def _register_default_tools(self):
        """Register all default tools"""
        self.register(BashTool(self.workspace_dir))
        self.register(FileReadTool(self.workspace_dir))
        self.register(FileWriteTool(self.workspace_dir))
        self.register(FileEditTool(self.workspace_dir))
        self.register(ListFilesTool(self.workspace_dir))
        self.register(WebSearchTool())
        self.register(WebFetchTool())
        self.register(ImageGenTool(self.workspace_dir))
        self.register(AskUserTool())
    
    def register(self, tool: Tool):
        """Register a tool"""
        self._tools[tool.name] = tool
    
    def unregister(self, tool_name: str):
        """Unregister a tool"""
        if tool_name in self._tools:
            del self._tools[tool_name]
    
    def get(self, tool_name: str) -> Optional[Tool]:
        """Get a tool by name"""
        return self._tools.get(tool_name)
    
    def list_tools(self) -> List[str]:
        """List all registered tool names"""
        return list(self._tools.keys())
    
    def get_definitions(self) -> List[Dict]:
        """Get tool definitions for LLM"""
        return [tool.to_definition() for tool in self._tools.values()]
    
    async def execute(self, tool_name: str, **kwargs) -> ToolResult:
        """Execute a tool by name"""
        tool = self.get(tool_name)
        if not tool:
            return ToolResult(
                success=False,
                output="",
                error=f"Unknown tool: {tool_name}"
            )
        
        return await tool.execute(**kwargs)
