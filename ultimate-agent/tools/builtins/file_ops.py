"""
File operations tools
"""
import os
from pathlib import Path
from typing import Any, Dict
from ..base import Tool, ToolResult


class FileReadTool(Tool):
    """Read file contents"""
    
    def __init__(self, workspace_dir: str = None):
        self.workspace_dir = workspace_dir or os.getcwd()
    
    @property
    def name(self) -> str:
        return "read_file"
    
    @property
    def description(self) -> str:
        return "Read the contents of a file from the workspace."
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Relative file path"}
            },
            "required": ["path"]
        }
    
    async def execute(self, path: str, **kwargs) -> ToolResult:
        file_path = Path(self.workspace_dir) / path
        
        if not file_path.exists():
            return ToolResult(False, "", f"File not found: {path}")
        
        try:
            content = file_path.read_text(encoding='utf-8')
            if len(content) > 50000:
                content = content[:50000] + "\n\n... (truncated)"
            return ToolResult(True, content)
        except Exception as e:
            return ToolResult(False, "", str(e))


class FileWriteTool(Tool):
    """Write content to a file"""
    
    def __init__(self, workspace_dir: str = None):
        self.workspace_dir = workspace_dir or os.getcwd()
    
    @property
    def name(self) -> str:
        return "write_file"
    
    @property
    def description(self) -> str:
        return "Create or overwrite a file with the given content."
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Relative file path"},
                "content": {"type": "string", "description": "File content to write"}
            },
            "required": ["path", "content"]
        }
    
    async def execute(self, path: str, content: str, **kwargs) -> ToolResult:
        file_path = Path(self.workspace_dir) / path
        
        try:
            file_path.parent.mkdir(parents=True, exist_ok=True)
            file_path.write_text(content, encoding='utf-8')
            return ToolResult(True, f"Wrote {len(content)} chars to {path}")
        except Exception as e:
            return ToolResult(False, "", str(e))


class FileEditTool(Tool):
    """Edit a file by replacing text"""
    
    def __init__(self, workspace_dir: str = None):
        self.workspace_dir = workspace_dir or os.getcwd()
    
    @property
    def name(self) -> str:
        return "edit_file"
    
    @property
    def description(self) -> str:
        return "Edit a file by finding and replacing text. Only first occurrence is replaced."
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Relative file path"},
                "old_text": {"type": "string", "description": "Text to find"},
                "new_text": {"type": "string", "description": "Replacement text"}
            },
            "required": ["path", "old_text", "new_text"]
        }
    
    async def execute(self, path: str, old_text: str, new_text: str, **kwargs) -> ToolResult:
        file_path = Path(self.workspace_dir) / path
        
        if not file_path.exists():
            return ToolResult(False, "", f"File not found: {path}")
        
        try:
            content = file_path.read_text(encoding='utf-8')
            if old_text not in content:
                return ToolResult(False, "", f"Text not found in {path}")
            
            new_content = content.replace(old_text, new_text, 1)
            file_path.write_text(new_content, encoding='utf-8')
            return ToolResult(True, f"Edited {path}")
        except Exception as e:
            return ToolResult(False, "", str(e))


class ListFilesTool(Tool):
    """List files in workspace"""
    
    def __init__(self, workspace_dir: str = None):
        self.workspace_dir = workspace_dir or os.getcwd()
    
    @property
    def name(self) -> str:
        return "list_files"
    
    @property
    def description(self) -> str:
        return "List files and directories in the workspace."
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Directory path (default: workspace root)", "default": "."}
            }
        }
    
    async def execute(self, path: str = ".", **kwargs) -> ToolResult:
        dir_path = Path(self.workspace_dir) / path
        
        if not dir_path.exists():
            return ToolResult(False, "", f"Directory not found: {path}")
        
        try:
            entries = []
            for item in sorted(dir_path.iterdir()):
                if item.name.startswith('.'):
                    continue
                if item.is_dir():
                    entries.append(f"📁 {item.name}/")
                else:
                    size = item.stat().st_size
                    entries.append(f"📄 {item.name} ({self._format_size(size)})")
            
            return ToolResult(True, "\n".join(entries) or "(empty)")
        except Exception as e:
            return ToolResult(False, "", str(e))
    
    def _format_size(self, size: int) -> str:
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size < 1024:
                return f"{size:.1f}{unit}"
            size /= 1024
        return f"{size:.1f}TB"
