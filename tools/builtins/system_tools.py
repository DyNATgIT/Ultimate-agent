"""
System tools - Hardware and process info
"""
import platform
import os
from typing import Any, Dict
from ..base import Tool, ToolResult


class SystemInfoTool(Tool):
    """Get system information"""
    
    @property
    def name(self) -> str:
        return "system_info"
    
    @property
    def description(self) -> str:
        return "Get system information including OS, CPU, RAM, and disk."
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {}
        }
    
    async def execute(self, **kwargs) -> ToolResult:
        try:
            import psutil
            
            info = {
                "os": platform.system(),
                "os_version": platform.version(),
                "cpu": platform.processor(),
                "cpu_cores": os.cpu_count(),
                "ram_total": f"{psutil.virtual_memory().total / (1024**3):.1f} GB",
                "ram_available": f"{psutil.virtual_memory().available / (1024**3):.1f} GB",
                "disk_total": f"{psutil.disk_usage('/').total / (1024**3):.1f} GB",
                "disk_free": f"{psutil.disk_usage('/').free / (1024**3):.1f} GB"
            }
            
            # Try to get GPU info
            try:
                import subprocess
                result = subprocess.run(['nvidia-smi', '--query-gpu=name,memory.total,memory.free', '--format=csv,noheader'], 
                                      capture_output=True, text=True)
                if result.returncode == 0:
                    info["gpu"] = result.stdout.strip()
            except:
                info["gpu"] = "Not available"
            
            formatted = "\n".join(f"{k}: {v}" for k, v in info.items())
            return ToolResult(True, formatted)
        except Exception as e:
            return ToolResult(False, "", str(e))
