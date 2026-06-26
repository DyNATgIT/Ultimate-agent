"""
Extra Tools - More capabilities for the agent
"""
import os
import sys
import json
import hashlib
import base64
from typing import Any, Dict
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from tools.base import Tool, ToolResult


class DateTimeTool(Tool):
    """Get current date and time"""
    
    @property
    def name(self) -> str:
        return "get_datetime"
    
    @property
    def description(self) -> str:
        return "Get the current date, time, and timezone info."
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return {"type": "object", "properties": {}}
    
    async def execute(self, **kwargs) -> ToolResult:
        now = datetime.now()
        return ToolResult(True, f"""Current Date & Time:
Date: {now.strftime('%Y-%m-%d')}
Time: {now.strftime('%H:%M:%S')}
Day: {now.strftime('%A')}
Month: {now.strftime('%B')}
Year: {now.year}
Timezone: {now.astimezone().tzname()}""")


class MathTool(Tool):
    """Calculate math expressions"""
    
    @property
    def name(self) -> str:
        return "calculate"
    
    @property
    def description(self) -> str:
        return "Calculate math expressions. Supports +, -, *, /, **, sqrt, sin, cos, etc."
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "expression": {"type": "string", "description": "Math expression to calculate"}
            },
            "required": ["expression"]
        }
    
    async def execute(self, expression: str, **kwargs) -> ToolResult:
        try:
            import math
            
            # Safe math evaluation
            allowed_names = {
                'abs': abs, 'round': round,
                'sqrt': math.sqrt, 'sin': math.sin, 'cos': math.cos,
                'tan': math.tan, 'log': math.log, 'pi': math.pi, 'e': math.e
            }
            
            result = eval(expression, {"__builtins__": {}}, allowed_names)
            return ToolResult(True, f"{expression} = {result}")
        except Exception as e:
            return ToolResult(False, "", f"Math error: {str(e)}")


class HashTool(Tool):
    """Generate hash of text or file"""
    
    @property
    def name(self) -> str:
        return "generate_hash"
    
    @property
    def description(self) -> str:
        return "Generate MD5, SHA1, or SHA256 hash of text."
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "text": {"type": "string", "description": "Text to hash"},
                "algorithm": {"type": "string", "description": "Hash algorithm (md5, sha1, sha256)", "default": "md5"}
            },
            "required": ["text"]
        }
    
    async def execute(self, text: str, algorithm: str = "md5", **kwargs) -> ToolResult:
        try:
            text_bytes = text.encode('utf-8')
            
            if algorithm == "md5":
                hash_obj = hashlib.md5(text_bytes)
            elif algorithm == "sha1":
                hash_obj = hashlib.sha1(text_bytes)
            elif algorithm == "sha256":
                hash_obj = hashlib.sha256(text_bytes)
            else:
                return ToolResult(False, "", f"Unknown algorithm: {algorithm}")
            
            return ToolResult(True, f"{algorithm.upper()} hash: {hash_obj.hexdigest()}")
        except Exception as e:
            return ToolResult(False, "", str(e))


class Base64Tool(Tool):
    """Encode/decode base64"""
    
    @property
    def name(self) -> str:
        return "base64"
    
    @property
    def description(self) -> str:
        return "Encode or decode base64 text."
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "text": {"type": "string", "description": "Text to encode/decode"},
                "action": {"type": "string", "description": "encode or decode"}
            },
            "required": ["text", "action"]
        }
    
    async def execute(self, text: str, action: str, **kwargs) -> ToolResult:
        try:
            if action == "encode":
                result = base64.b64encode(text.encode()).decode()
                return ToolResult(True, f"Encoded: {result}")
            elif action == "decode":
                result = base64.b64decode(text).decode()
                return ToolResult(True, f"Decoded: {result}")
            else:
                return ToolResult(False, "", "Action must be 'encode' or 'decode'")
        except Exception as e:
            return ToolResult(False, "", str(e))


class UUIDTool(Tool):
    """Generate UUID"""
    
    @property
    def name(self) -> str:
        return "generate_uuid"
    
    @property
    def description(self) -> str:
        return "Generate a unique identifier (UUID)."
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return {"type": "object", "properties": {}}
    
    async def execute(self, **kwargs) -> ToolResult:
        import uuid
        return ToolResult(True, f"UUID: {str(uuid.uuid4())}")


class PasswordGeneratorTool(Tool):
    """Generate secure passwords"""
    
    @property
    def name(self) -> str:
        return "generate_password"
    
    @property
    def description(self) -> str:
        return "Generate a secure random password."
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "length": {"type": "integer", "description": "Password length", "default": 16}
            }
        }
    
    async def execute(self, length: int = 16, **kwargs) -> ToolResult:
        import secrets
        import string
        
        chars = string.ascii_letters + string.digits + "!@#$%^&*"
        password = ''.join(secrets.choice(chars) for _ in range(length))
        
        return ToolResult(True, f"Generated password: {password}")


class TextAnalyzerTool(Tool):
    """Analyze text statistics"""
    
    @property
    def name(self) -> str:
        return "analyze_text"
    
    @property
    def description(self) -> str:
        return "Analyze text: word count, character count, sentences, etc."
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "text": {"type": "string", "description": "Text to analyze"}
            },
            "required": ["text"]
        }
    
    async def execute(self, text: str, **kwargs) -> ToolResult:
        words = text.split()
        sentences = text.split('.') + text.split('!') + text.split('?')
        sentences = [s for s in sentences if s.strip()]
        
        return ToolResult(True, f"""Text Analysis:
Characters: {len(text)}
Words: {len(words)}
Sentences: {len(sentences)}
Paragraphs: {text.count(chr(10)) + 1}
Avg word length: {sum(len(w) for w in words) / max(len(words), 1):.1f}""")


class UrlShortenerTool(Tool):
    """Shorten URLs"""
    
    @property
    def name(self) -> str:
        return "shorten_url"
    
    @property
    def description(self) -> str:
        return "Shorten a URL using TinyURL."
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "URL to shorten"}
            },
            "required": ["url"]
        }
    
    async def execute(self, url: str, **kwargs) -> ToolResult:
        try:
            import httpx
            
            async with httpx.AsyncClient() as client:
                response = await client.get(f"https://tinyurl.com/api-create.php?url={url}")
                
                if response.status_code == 200:
                    short_url = response.text
                    return ToolResult(True, f"Shortened URL: {short_url}")
                else:
                    return ToolResult(False, "", "Failed to shorten URL")
        except Exception as e:
            return ToolResult(False, "", str(e))


class ColorConverterTool(Tool):
    """Convert color formats"""
    
    @property
    def name(self) -> str:
        return "convert_color"
    
    @property
    def description(self) -> str:
        return "Convert between color formats (hex, rgb, hsl)."
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "color": {"type": "string", "description": "Color value (e.g., #FF0000 or rgb(255,0,0))"},
                "to": {"type": "string", "description": "Target format (hex, rgb, hsl)"}
            },
            "required": ["color", "to"]
        }
    
    async def execute(self, color: str, to: str, **kwargs) -> ToolResult:
        try:
            color = color.strip()
            
            # Parse input
            if color.startswith('#'):
                # Hex to RGB
                hex_color = color.lstrip('#')
                r, g, b = int(hex_color[0:2], 16), int(hex_color[2:4], 16), int(hex_color[4:6], 16)
            elif color.startswith('rgb'):
                # Parse rgb(r, g, b)
                nums = color.replace('rgb(', '').replace(')', '').split(',')
                r, g, b = int(nums[0]), int(nums[1]), int(nums[2])
            else:
                return ToolResult(False, "", f"Unknown color format: {color}")
            
            # Convert to target format
            if to == 'hex':
                result = f"#{r:02x}{g:02x}{b:02x}"
            elif to == 'rgb':
                result = f"rgb({r}, {g}, {b})"
            elif to == 'hsl':
                # Convert RGB to HSL
                r_norm, g_norm, b_norm = r/255, g/255, b/255
                max_val = max(r_norm, g_norm, b_norm)
                min_val = min(r_norm, g_norm, b_norm)
                l = (max_val + min_val) / 2
                
                if max_val == min_val:
                    h = s = 0
                else:
                    d = max_val - min_val
                    s = d / (2 - max_val - min_val) if l > 0.5 else d / (max_val + min_val)
                    if max_val == r_norm:
                        h = (g_norm - b_norm) / d + (6 if g_norm < b_norm else 0)
                    elif max_val == g_norm:
                        h = (b_norm - r_norm) / d + 2
                    else:
                        h = (r_norm - g_norm) / d + 4
                    h /= 6
                
                result = f"hsl({h*360:.0f}, {s*100:.0f}%, {l*100:.0f}%)"
            else:
                return ToolResult(False, "", f"Unknown format: {to}")
            
            return ToolResult(True, f"Color: {result}")
        except Exception as e:
            return ToolResult(False, "", str(e))
