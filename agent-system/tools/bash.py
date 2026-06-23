"""
Bash tool - Execute shell commands in sandbox
"""
import asyncio
import os
import subprocess
from typing import Any, Dict
from .base import Tool, ToolResult


class BashTool(Tool):
    """Execute bash commands in a sandboxed environment"""
    
    def __init__(self, workspace_dir: str = None, timeout: int = 120):
        self.workspace_dir = workspace_dir or os.path.expanduser("~/agent-workspace")
        self.timeout = timeout
        os.makedirs(self.workspace_dir, exist_ok=True)
    
    @property
    def name(self) -> str:
        return "bash"
    
    @property
    def description(self) -> str:
        return """Execute a bash command in the sandboxed environment. 
Use this to run shell commands, install packages, compile code, run scripts, etc.
Commands run in the workspace directory. 
Working directory changes and shell variables are NOT preserved between calls.
Maximum execution time is 120 seconds."""
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "command": {
                    "type": "string",
                    "description": "The bash command to execute"
                },
                "timeout": {
                    "type": "integer",
                    "description": "Maximum seconds before timeout (default: 120)",
                    "default": 120
                }
            },
            "required": ["command"]
        }
    
    async def execute(self, command: str, timeout: int = None, **kwargs) -> ToolResult:
        timeout = timeout or self.timeout
        
        try:
            # Run command in subprocess
            process = await asyncio.create_subprocess_shell(
                command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=self.workspace_dir,
                env={**os.environ, "HOME": self.workspace_dir}
            )
            
            try:
                stdout, stderr = await asyncio.wait_for(
                    process.communicate(),
                    timeout=timeout
                )
            except asyncio.TimeoutError:
                process.kill()
                await process.wait()
                return ToolResult(
                    success=False,
                    output="",
                    error=f"Command timed out after {timeout} seconds"
                )
            
            stdout_str = stdout.decode('utf-8', errors='replace')
            stderr_str = stderr.decode('utf-8', errors='replace')
            
            output = stdout_str
            if stderr_str:
                if output:
                    output += "\n[STDERR]\n"
                output += stderr_str
            
            if not output:
                output = "(no output)"
            
            return ToolResult(
                success=process.returncode == 0,
                output=output,
                error=stderr_str if process.returncode != 0 else None,
                metadata={"return_code": process.returncode}
            )
            
        except Exception as e:
            return ToolResult(
                success=False,
                output="",
                error=f"Failed to execute command: {str(e)}"
            )
