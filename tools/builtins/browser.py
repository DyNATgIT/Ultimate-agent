"""
Browser Automation Tools

Let the agent:
- Open websites
- Take screenshots
- Fill forms
- Extract data
- Click buttons
"""
import os
import sys
import asyncio
from typing import Any, Dict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from tools.base import Tool, ToolResult


class BrowserOpenTool(Tool):
    """Open a URL in browser"""
    
    @property
    def name(self) -> str:
        return "browser_open"
    
    @property
    def description(self) -> str:
        return "Open a URL and get the page title and content."
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "URL to open"}
            },
            "required": ["url"]
        }
    
    async def execute(self, url: str, **kwargs) -> ToolResult:
        try:
            from playwright.async_api import async_playwright
            
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True)
                page = await browser.new_page()
                await page.goto(url, wait_until="networkidle", timeout=30000)
                
                title = await page.title()
                content = await page.content()
                
                # Extract text content
                import re
                text = re.sub(r'<script[^>]*>.*?</script>', '', content, flags=re.DOTALL)
                text = re.sub(r'<style[^>]*>.*?</style>', '', text, flags=re.DOTALL)
                text = re.sub(r'<[^>]+>', ' ', text)
                text = re.sub(r'\s+', ' ', text).strip()
                
                if len(text) > 2000:
                    text = text[:2000] + "..."
                
                await browser.close()
                
                return ToolResult(True, f"Page: {title}\n\n{text}")
        
        except ImportError:
            return ToolResult(False, "", "Playwright not installed. Run: pip install playwright && python -m playwright install chromium")
        except Exception as e:
            return ToolResult(False, "", str(e))


class BrowserScreenshotTool(Tool):
    """Take a screenshot of a webpage"""
    
    def __init__(self, workspace_dir: str = None):
        self.workspace_dir = workspace_dir or os.getcwd()
    
    @property
    def name(self) -> str:
        return "browser_screenshot"
    
    @property
    def description(self) -> str:
        return "Take a screenshot of a webpage and save it as an image."
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "URL to screenshot"},
                "filename": {"type": "string", "description": "Filename to save", "default": "screenshot.png"}
            },
            "required": ["url"]
        }
    
    async def execute(self, url: str, filename: str = "screenshot.png", **kwargs) -> ToolResult:
        try:
            from playwright.async_api import async_playwright
            
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True)
                page = await browser.new_page(viewport={"width": 1280, "height": 720})
                await page.goto(url, wait_until="networkidle", timeout=30000)
                
                # Wait a bit for page to fully render
                await page.wait_for_timeout(2000)
                
                filepath = Path(self.workspace_dir) / filename
                await page.screenshot(path=str(filepath), full_page=False)
                await browser.close()
                
                # Return with image marker
                return ToolResult(True, f"Screenshot saved: {filename}\n[IMAGE:{filename}]")
        
        except ImportError:
            return ToolResult(False, "", "Playwright not installed. Run: pip install playwright && python -m playwright install chromium")
        except Exception as e:
            return ToolResult(False, "", str(e))


class BrowserExtractTool(Tool):
    """Extract text from a webpage"""
    
    @property
    def name(self) -> str:
        return "browser_extract"
    
    @property
    def description(self) -> str:
        return "Extract text content from a webpage."
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "URL to extract from"},
                "max_length": {"type": "integer", "description": "Max text length", "default": 5000}
            },
            "required": ["url"]
        }
    
    async def execute(self, url: str, max_length: int = 5000, **kwargs) -> ToolResult:
        try:
            from playwright.async_api import async_playwright
            import re
            
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True)
                page = await browser.new_page()
                await page.goto(url, wait_until="networkidle", timeout=30000)
                
                content = await page.content()
                await browser.close()
            
            # Remove script and style tags
            content = re.sub(r'<script[^>]*>.*?</script>', '', content, flags=re.DOTALL)
            content = re.sub(r'<style[^>]*>.*?</style>', '', content, flags=re.DOTALL)
            
            # Remove HTML tags
            content = re.sub(r'<[^>]+>', ' ', content)
            
            # Clean up whitespace
            content = re.sub(r'\s+', ' ', content)
            content = content.strip()
            
            if len(content) > max_length:
                content = content[:max_length] + "..."
            
            return ToolResult(True, content)
        
        except ImportError:
            return ToolResult(False, "", "Playwright not installed. Run: pip install playwright && python -m playwright install chromium")
        except Exception as e:
            return ToolResult(False, "", str(e))


class BrowserFormFillTool(Tool):
    """Fill a form on a webpage"""
    
    @property
    def name(self) -> str:
        return "browser_fill_form"
    
    @property
    def description(self) -> str:
        return "Fill out a form on a webpage."
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "URL with form"},
                "fields": {
                    "type": "object",
                    "description": "Form fields as {selector: value}"
                }
            },
            "required": ["url", "fields"]
        }
    
    async def execute(self, url: str, fields: dict, **kwargs) -> ToolResult:
        try:
            from playwright.async_api import async_playwright
            
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True)
                page = await browser.new_page()
                await page.goto(url, wait_until="networkidle", timeout=30000)
                
                # Fill each field
                for selector, value in fields.items():
                    await page.fill(selector, value)
                
                await browser.close()
                
                return ToolResult(True, f"Form filled with {len(fields)} fields")
        
        except ImportError:
            return ToolResult(False, "", "Playwright not installed")
        except Exception as e:
            return ToolResult(False, "", str(e))


class BrowserClickTool(Tool):
    """Click an element on a webpage"""
    
    @property
    def name(self) -> str:
        return "browser_click"
    
    @property
    def description(self) -> str:
        return "Click an element on a webpage."
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "URL"},
                "selector": {"type": "string", "description": "CSS selector to click"}
            },
            "required": ["url", "selector"]
        }
    
    async def execute(self, url: str, selector: str, **kwargs) -> ToolResult:
        try:
            from playwright.async_api import async_playwright
            
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True)
                page = await browser.new_page()
                await page.goto(url, wait_until="networkidle", timeout=30000)
                
                # Click the element
                await page.click(selector)
                
                await browser.close()
                
                return ToolResult(True, f"Clicked: {selector}")
        
        except ImportError:
            return ToolResult(False, "", "Playwright not installed")
        except Exception as e:
            return ToolResult(False, "", str(e))
