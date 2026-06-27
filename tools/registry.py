"""
Tool Registry - Manages all available tools
"""
import sys
from pathlib import Path
from typing import Dict, List, Optional

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from tools.base import Tool, ToolResult
from tools.builtins.bash import BashTool
from tools.builtins.file_ops import FileReadTool, FileWriteTool, FileEditTool, ListFilesTool
from tools.builtins.web_tools import WebSearchTool, WebFetchTool
from tools.builtins.system_tools import SystemInfoTool
from tools.builtins.free_apis import (
    WeatherTool, DictionaryTool, StockTool, NASATool,
    QRCodeTool, CurrencyTool, IPInfoTool, JokeTool,
    CatFactTool, DogImageTool, AdviceTool, BoredTool
)
from tools.builtins.browser import (
    BrowserOpenTool, BrowserScreenshotTool, BrowserExtractTool,
    BrowserFormFillTool, BrowserClickTool
)
from tools.builtins.extra_tools import (
    DateTimeTool, MathTool, HashTool, Base64Tool,
    UUIDTool, PasswordGeneratorTool, TextAnalyzerTool,
    UrlShortenerTool, ColorConverterTool
)
from tools.builtins.document_tools import (
    ReadPDFTool, ReadCSVTool, ReadExcelTool,
    ReadJSONTool, ReadMarkdownTool, SummarizeDocumentTool
)

# Project development tools
from tools.builtins.dev_tools import (
    CreateProjectTool, GitOpsTool, RunTestsTool, RunLinterTool,
    InstallDepsTool, CodeReviewTool, ProjectReadTool,
    GenerateTestsTool, RefactorCodeTool,
)


class ToolRegistry:
    """Registry for managing tools"""
    
    def __init__(self, workspace_dir: str = None):
        self.workspace_dir = workspace_dir
        self._tools: Dict[str, Tool] = {}
        self._register_default_tools()
    
    def _register_default_tools(self):
        """Register all default tools"""
        # Core tools
        self.register(BashTool(self.workspace_dir))
        self.register(FileReadTool(self.workspace_dir))
        self.register(FileWriteTool(self.workspace_dir))
        self.register(FileEditTool(self.workspace_dir))
        self.register(ListFilesTool(self.workspace_dir))
        
        # Web tools
        self.register(WebSearchTool())
        self.register(WebFetchTool())
        
        # System tools
        self.register(SystemInfoTool())
        
        # Free API tools (no key required!)
        self.register(WeatherTool())
        self.register(DictionaryTool())
        self.register(StockTool())
        self.register(NASATool())
        self.register(QRCodeTool())
        self.register(CurrencyTool())
        self.register(IPInfoTool())
        self.register(JokeTool())
        self.register(CatFactTool())
        self.register(DogImageTool())
        self.register(AdviceTool())
        self.register(BoredTool())
        
        # Browser tools
        self.register(BrowserOpenTool())
        self.register(BrowserScreenshotTool(self.workspace_dir))
        self.register(BrowserExtractTool())
        self.register(BrowserFormFillTool())
        self.register(BrowserClickTool())
        
        # Extra tools
        self.register(DateTimeTool())
        self.register(MathTool())
        self.register(HashTool())
        self.register(Base64Tool())
        self.register(UUIDTool())
        self.register(PasswordGeneratorTool())
        self.register(TextAnalyzerTool())
        self.register(UrlShortenerTool())
        self.register(ColorConverterTool())
        
        # Document tools
        self.register(ReadPDFTool(self.workspace_dir))
        self.register(ReadCSVTool(self.workspace_dir))
        self.register(ReadExcelTool(self.workspace_dir))
        self.register(ReadJSONTool(self.workspace_dir))
        self.register(ReadMarkdownTool(self.workspace_dir))
        self.register(SummarizeDocumentTool(self.workspace_dir))
        
        # Project development tools
        self.register(CreateProjectTool())
        self.register(GitOpsTool())
        self.register(RunTestsTool())
        self.register(RunLinterTool())
        self.register(InstallDepsTool())
        self.register(CodeReviewTool())
        self.register(ProjectReadTool())
        self.register(GenerateTestsTool())
        self.register(RefactorCodeTool())
    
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
        return [tool.to_openai_function() for tool in self._tools.values()]
    
    async def execute(self, tool_name: str, **kwargs) -> ToolResult:
        """Execute a tool by name"""
        tool = self.get(tool_name)
        if not tool:
            return ToolResult(False, "", f"Unknown tool: {tool_name}")
        
        return await tool.execute(**kwargs)
    
    def get_tools_summary(self) -> str:
        """Get summary of all tools"""
        summary = "Available tools:\n"
        for name, tool in self._tools.items():
            summary += f"- {name}: {tool.description}\n"
        return summary
