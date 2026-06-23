"""
File operations tools - Read, write, edit, list files
"""
import os
import json
from typing import Any, Dict, List
from pathlib import Path
from .base import Tool, ToolResult


class FileReadTool(Tool):
    """Read file contents"""
    
    def __init__(self, workspace_dir: str = None):
        self.workspace_dir = workspace_dir or os.path.expanduser("~/agent-workspace")
    
    @property
    def name(self) -> str:
        return "read_file"
    
    @property
    def description(self) -> str:
        return """Read the contents of a file from the workspace.
Returns the file content as text. For images (jpg, png, webp, gif), returns metadata.
Use this to examine existing files before editing them."""
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Relative file path in the workspace"
                }
            },
            "required": ["path"]
        }
    
    async def execute(self, path: str, **kwargs) -> ToolResult:
        file_path = Path(self.workspace_dir) / path
        
        if not file_path.exists():
            return ToolResult(
                success=False,
                output="",
                error=f"File not found: {path}"
            )
        
        try:
            # Check if it's an image
            image_extensions = {'.jpg', '.jpeg', '.png', '.webp', '.gif', '.bmp'}
            if file_path.suffix.lower() in image_extensions:
                size = file_path.stat().st_size
                return ToolResult(
                    success=True,
                    output=f"Image file: {path}\nSize: {size} bytes\nType: {file_path.suffix}",
                    metadata={"type": "image", "size": size}
                )
            
            content = file_path.read_text(encoding='utf-8')
            
            # Truncate very large files
            if len(content) > 100000:
                content = content[:100000] + "\n\n... (file truncated, showing first 100KB)"
            
            return ToolResult(
                success=True,
                output=content,
                metadata={"size": len(content)}
            )
            
        except Exception as e:
            return ToolResult(
                success=False,
                output="",
                error=f"Failed to read file: {str(e)}"
            )


class FileWriteTool(Tool):
    """Write content to a file"""
    
    def __init__(self, workspace_dir: str = None):
        self.workspace_dir = workspace_dir or os.path.expanduser("~/agent-workspace")
    
    @property
    def name(self) -> str:
        return "write_file"
    
    @property
    def description(self) -> str:
        return """Create or overwrite a file in the workspace with the given content.
Creates parent directories if they don't exist.
Use this to create new files or completely replace file contents."""
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Relative file path in the workspace"
                },
                "content": {
                    "type": "string",
                    "description": "The full content to write to the file"
                }
            },
            "required": ["path", "content"]
        }
    
    async def execute(self, path: str, content: str, **kwargs) -> ToolResult:
        file_path = Path(self.workspace_dir) / path
        
        try:
            # Create parent directories
            file_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Write file
            file_path.write_text(content, encoding='utf-8')
            
            return ToolResult(
                success=True,
                output=f"Successfully wrote {len(content)} characters to {path}",
                metadata={"path": path, "size": len(content)}
            )
            
        except Exception as e:
            return ToolResult(
                success=False,
                output="",
                error=f"Failed to write file: {str(e)}"
            )


class FileEditTool(Tool):
    """Edit a file by replacing text"""
    
    def __init__(self, workspace_dir: str = None):
        self.workspace_dir = workspace_dir or os.path.expanduser("~/agent-workspace")
    
    @property
    def name(self) -> str:
        return "edit_file"
    
    @property
    def description(self) -> str:
        return """Edit a file by finding and replacing text. Uses exact string matching.
Only the first occurrence is replaced. Use read_file first to see the current content.
For major changes, consider using write_file instead."""
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Relative file path in the workspace"
                },
                "old_text": {
                    "type": "string",
                    "description": "The text to find and replace"
                },
                "new_text": {
                    "type": "string",
                    "description": "The replacement text (use empty string to delete)"
                }
            },
            "required": ["path", "old_text", "new_text"]
        }
    
    async def execute(self, path: str, old_text: str, new_text: str, **kwargs) -> ToolResult:
        file_path = Path(self.workspace_dir) / path
        
        if not file_path.exists():
            return ToolResult(
                success=False,
                output="",
                error=f"File not found: {path}"
            )
        
        try:
            content = file_path.read_text(encoding='utf-8')
            
            if old_text not in content:
                return ToolResult(
                    success=False,
                    output="",
                    error=f"Text not found in {path}. Make sure the text matches exactly."
                )
            
            # Replace first occurrence
            new_content = content.replace(old_text, new_text, 1)
            file_path.write_text(new_content, encoding='utf-8')
            
            return ToolResult(
                success=True,
                output=f"Successfully edited {path}",
                metadata={"path": path}
            )
            
        except Exception as e:
            return ToolResult(
                success=False,
                output="",
                error=f"Failed to edit file: {str(e)}"
            )


class ListFilesTool(Tool):
    """List files in workspace"""
    
    def __init__(self, workspace_dir: str = None):
        self.workspace_dir = workspace_dir or os.path.expanduser("~/agent-workspace")
    
    @property
    def name(self) -> str:
        return "list_files"
    
    @property
    def description(self) -> str:
        return """List files and directories in the workspace.
Returns a tree-like view of the directory structure."""
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Relative directory path (default: workspace root)",
                    "default": "."
                },
                "max_depth": {
                    "type": "integer",
                    "description": "Maximum depth to traverse (default: 3)",
                    "default": 3
                }
            }
        }
    
    async def execute(self, path: str = ".", max_depth: int = 3, **kwargs) -> ToolResult:
        dir_path = Path(self.workspace_dir) / path
        
        if not dir_path.exists():
            return ToolResult(
                success=False,
                output="",
                error=f"Directory not found: {path}"
            )
        
        try:
            tree = self._build_tree(dir_path, max_depth=max_depth)
            return ToolResult(
                success=True,
                output=tree
            )
            
        except Exception as e:
            return ToolResult(
                success=False,
                output="",
                error=f"Failed to list files: {str(e)}"
            )
    
    def _build_tree(self, path: Path, prefix: str = "", max_depth: int = 3, current_depth: int = 0) -> str:
        if current_depth >= max_depth:
            return prefix + "...\n"
        
        lines = []
        entries = sorted(path.iterdir(), key=lambda x: (x.is_file(), x.name))
        
        # Skip hidden files and common ignore patterns
        skip = {'.git', 'node_modules', '__pycache__', '.venv', 'venv'}
        entries = [e for e in entries if e.name not in skip and not e.name.startswith('.')]
        
        for i, entry in enumerate(entries):
            is_last = i == len(entries) - 1
            connector = "└── " if is_last else "├── "
            
            if entry.is_dir():
                lines.append(f"{prefix}{connector}📁 {entry.name}/")
                extension = "    " if is_last else "│   "
                lines.append(self._build_tree(
                    entry, 
                    prefix + extension, 
                    max_depth, 
                    current_depth + 1
                ))
            else:
                size = entry.stat().st_size
                size_str = self._format_size(size)
                lines.append(f"{prefix}{connector}📄 {entry.name} ({size_str})")
        
        return "".join(lines)
    
    def _format_size(self, size: int) -> str:
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size < 1024:
                return f"{size:.1f}{unit}"
            size /= 1024
        return f"{size:.1f}TB"
