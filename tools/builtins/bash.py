"""
Bash tool - Execute shell commands
"""
import asyncio
import os
from typing import Any, Dict
from ..base import Tool, ToolResult


class BashTool(Tool):
    """Execute bash commands in sandboxed environment"""
    
    def __init__(self, workspace_dir: str = None):
        self.workspace_dir = workspace_dir or os.getcwd()
        self.timeout = 120
    
    @property
    def name(self) -> str:
        return "bash"
    
    @property
    def description(self) -> str:
        return "Execute a bash command. Use for running scripts, installing packages, system commands."
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "command": {
                    "type": "string",
                    "description": "The bash command to execute"
                }
            },
            "required": ["command"]
        }
    
    async def execute(self, command: str, **kwargs) -> ToolResult:
        try:
            process = await asyncio.create_subprocess_shell(
                command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=self.workspace_dir
            )
            
            try:
                stdout, stderr = await asyncio.wait_for(
                    process.communicate(),
                    timeout=self.timeout
                )
            except asyncio.TimeoutError:
                process.kill()
                return ToolResult(False, "", f"Command timed out after {self.timeout}s")
            
            stdout_str = stdout.decode('utf-8', errors='replace')
            stderr_str = stderr.decode('utf-8', errors='replace')
            
            output = stdout_str
            if stderr_str:
                output += "\n[STDERR]\n" + stderr_str
            
            return ToolResult(
                success=process.returncode == 0,
                output=output or "(no output)",
                error=stderr_str if process.returncode != 0 else None
            )
        except Exception as e:
            return ToolResult(False, "", str(e))
