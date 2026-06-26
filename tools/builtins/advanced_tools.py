"""
Advanced Tools - More capabilities for the agent

Includes:
- Email tools
- Calendar tools
- Database tools
- API tools
- And more
"""
import os
import sys
import json
import asyncio
from typing import Any, Dict, List
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from tools.base import Tool, ToolResult


class SendEmailTool(Tool):
    """Send emails (requires SMTP configuration)"""
    
    @property
    def name(self) -> str:
        return "send_email"
    
    @property
    def description(self) -> str:
        return "Send an email. Requires SMTP configuration in .env file."
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "to": {"type": "string", "description": "Recipient email"},
                "subject": {"type": "string", "description": "Email subject"},
                "body": {"type": "string", "description": "Email body"}
            },
            "required": ["to", "subject", "body"]
        }
    
    async def execute(self, to: str, subject: str, body: str, **kwargs) -> ToolResult:
        # Check if SMTP is configured
        smtp_host = os.getenv("SMTP_HOST")
        if not smtp_host:
            return ToolResult(False, "", "Email not configured. Add SMTP settings to .env")
        
        try:
            import smtplib
            from email.mime.text import MIMEText
            
            msg = MIMEText(body)
            msg['Subject'] = subject
            msg['From'] = os.getenv("SMTP_FROM", "agent@example.com")
            msg['To'] = to
            
            with smtplib.SMTP(smtp_host, int(os.getenv("SMTP_PORT", "587"))) as server:
                server.starttls()
                server.login(os.getenv("SMTP_USER"), os.getenv("SMTP_PASS"))
                server.send_message(msg)
            
            return ToolResult(True, f"Email sent to {to}")
        except Exception as e:
            return ToolResult(False, "", str(e))


class ReadJSONTool(Tool):
    """Read and parse JSON files"""
    
    def __init__(self, workspace_dir: str = None):
        self.workspace_dir = workspace_dir or os.getcwd()
    
    @property
    def name(self) -> str:
        return "read_json"
    
    @property
    def description(self) -> str:
        return "Read a JSON file and display its structure."
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Path to JSON file"}
            },
            "required": ["path"]
        }
    
    async def execute(self, path: str, **kwargs) -> ToolResult:
        try:
            file_path = Path(self.workspace_dir) / path
            if not file_path.exists():
                return ToolResult(False, "", f"File not found: {path}")
            
            with open(file_path, 'r') as f:
                data = json.load(f)
            
            formatted = json.dumps(data, indent=2)
            if len(formatted) > 10000:
                formatted = formatted[:10000] + "\n\n... (truncated)"
            
            return ToolResult(True, formatted)
        except Exception as e:
            return ToolResult(False, "", str(e))


class WriteJSONTool(Tool):
    """Write JSON files"""
    
    def __init__(self, workspace_dir: str = None):
        self.workspace_dir = workspace_dir or os.getcwd()
    
    @property
    def name(self) -> str:
        return "write_json"
    
    @property
    def description(self) -> str:
        return "Write data to a JSON file."
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Path to JSON file"},
                "data": {"type": "object", "description": "Data to write"}
            },
            "required": ["path", "data"]
        }
    
    async def execute(self, path: str, data: dict, **kwargs) -> ToolResult:
        try:
            file_path = Path(self.workspace_dir) / path
            file_path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(file_path, 'w') as f:
                json.dump(data, f, indent=2)
            
            return ToolResult(True, f"JSON written to {path}")
        except Exception as e:
            return ToolResult(False, "", str(e))


class RunPythonTool(Tool):
    """Run Python code"""
    
    def __init__(self, workspace_dir: str = None):
        self.workspace_dir = workspace_dir or os.getcwd()
    
    @property
    def name(self) -> str:
        return "run_python"
    
    @property
    def description(self) -> str:
        return "Run Python code and return the output."
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "code": {"type": "string", "description": "Python code to run"}
            },
            "required": ["code"]
        }
    
    async def execute(self, code: str, **kwargs) -> ToolResult:
        try:
            import subprocess
            import tempfile
            
            # Write code to temp file
            with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
                f.write(code)
                temp_path = f.name
            
            # Run code
            result = subprocess.run(
                ['python', temp_path],
                capture_output=True,
                text=True,
                timeout=30,
                cwd=self.workspace_dir
            )
            
            # Clean up
            os.unlink(temp_path)
            
            output = result.stdout
            if result.stderr:
                output += f"\n[STDERR]\n{result.stderr}"
            
            return ToolResult(
                result.returncode == 0,
                output or "(no output)",
                result.stderr if result.returncode != 0 else None
            )
        except Exception as e:
            return ToolResult(False, "", str(e))


class InstallPackageTool(Tool):
    """Install Python packages"""
    
    @property
    def name(self) -> str:
        return "install_package"
    
    @property
    def description(self) -> str:
        return "Install a Python package using pip."
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "package": {"type": "string", "description": "Package name to install"}
            },
            "required": ["package"]
        }
    
    async def execute(self, package: str, **kwargs) -> ToolResult:
        try:
            import subprocess
            
            result = subprocess.run(
                ['pip', 'install', package],
                capture_output=True,
                text=True,
                timeout=120
            )
            
            if result.returncode == 0:
                return ToolResult(True, f"Installed {package}")
            else:
                return ToolResult(False, "", result.stderr)
        except Exception as e:
            return ToolResult(False, "", str(e))


class ClipboardTool(Tool):
    """Copy/paste operations"""
    
    @property
    def name(self) -> str:
        return "clipboard"
    
    @property
    def description(self) -> str:
        return "Copy text to clipboard or paste from clipboard."
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "action": {"type": "string", "description": "copy or paste"},
                "text": {"type": "string", "description": "Text to copy (for copy action)"}
            },
            "required": ["action"]
        }
    
    async def execute(self, action: str, text: str = "", **kwargs) -> ToolResult:
        try:
            import pyperclip
            
            if action == "copy":
                pyperclip.copy(text)
                return ToolResult(True, "Copied to clipboard")
            elif action == "paste":
                content = pyperclip.paste()
                return ToolResult(True, f"Clipboard: {content}")
            else:
                return ToolResult(False, "", "Action must be 'copy' or 'paste'")
        except Exception as e:
            return ToolResult(False, "", str(e))


class NotificationTool(Tool):
    """Send desktop notifications"""
    
    @property
    def name(self) -> str:
        return "notify"
    
    @property
    def description(self) -> str:
        return "Send a desktop notification."
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "title": {"type": "string", "description": "Notification title"},
                "message": {"type": "string", "description": "Notification message"}
            },
            "required": ["title", "message"]
        }
    
    async def execute(self, title: str, message: str, **kwargs) -> ToolResult:
        try:
            # Try different notification methods
            import subprocess
            
            # Linux
            if sys.platform == "linux":
                subprocess.run(['notify-send', title, message])
            # macOS
            elif sys.platform == "darwin":
                script = f'display notification "{message}" with title "{title}"'
                subprocess.run(['osascript', '-e', script])
            # Windows
            elif sys.platform == "win32":
                # Use Windows toast notifications
                try:
                    from win10toast import ToastNotifier
                    toaster = ToastNotifier()
                    toaster.show_toast(title, message, duration=5)
                except:
                    print(f"Notification: {title} - {message}")
            
            return ToolResult(True, f"Notification sent: {title}")
        except Exception as e:
            return ToolResult(False, "", str(e))
