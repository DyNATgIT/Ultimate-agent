"""
Document Tools - Chat with PDFs, docs, etc. (Inspired by AnythingLLM)
"""
import os
import sys
from typing import Any, Dict, List
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from tools.base import Tool, ToolResult


class ReadPDFTool(Tool):
    """Read and extract text from PDF files"""
    
    def __init__(self, workspace_dir: str = None):
        self.workspace_dir = workspace_dir or os.getcwd()
    
    @property
    def name(self) -> str:
        return "read_pdf"
    
    @property
    def description(self) -> str:
        return "Read and extract text from a PDF file."
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Path to PDF file"},
                "pages": {"type": "string", "description": "Page range (e.g., '1-5' or 'all')", "default": "all"}
            },
            "required": ["path"]
        }
    
    async def execute(self, path: str, pages: str = "all", **kwargs) -> ToolResult:
        try:
            import PyPDF2
            
            file_path = Path(self.workspace_dir) / path
            if not file_path.exists():
                return ToolResult(False, "", f"File not found: {path}")
            
            with open(file_path, 'rb') as f:
                reader = PyPDF2.PdfReader(f)
                total_pages = len(reader.pages)
                
                # Parse page range
                if pages == "all":
                    page_range = range(total_pages)
                elif "-" in pages:
                    start, end = map(int, pages.split("-"))
                    page_range = range(start - 1, min(end, total_pages))
                else:
                    page_num = int(pages) - 1
                    page_range = range(page_num, min(page_num + 1, total_pages))
                
                text_parts = []
                for i in page_range:
                    page = reader.pages[i]
                    text_parts.append(f"--- Page {i + 1} ---\n{page.extract_text()}")
                
                text = "\n\n".join(text_parts)
                
                if len(text) > 50000:
                    text = text[:50000] + "\n\n... (truncated)"
                
                return ToolResult(True, f"PDF: {path} ({total_pages} pages)\n\n{text}")
        
        except ImportError:
            return ToolResult(False, "", "PyPDF2 not installed. Run: pip install PyPDF2")
        except Exception as e:
            return ToolResult(False, "", str(e))


class ReadCSVTool(Tool):
    """Read and analyze CSV files"""
    
    def __init__(self, workspace_dir: str = None):
        self.workspace_dir = workspace_dir or os.getcwd()
    
    @property
    def name(self) -> str:
        return "read_csv"
    
    @property
    def description(self) -> str:
        return "Read a CSV file and show summary statistics."
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Path to CSV file"},
                "rows": {"type": "integer", "description": "Number of rows to show", "default": 10}
            },
            "required": ["path"]
        }
    
    async def execute(self, path: str, rows: int = 10, **kwargs) -> ToolResult:
        try:
            import pandas as pd
            
            file_path = Path(self.workspace_dir) / path
            if not file_path.exists():
                return ToolResult(False, "", f"File not found: {path}")
            
            df = pd.read_csv(file_path)
            
            output = f"CSV: {path}\n"
            output += f"Rows: {len(df)}, Columns: {len(df.columns)}\n\n"
            output += f"Columns: {', '.join(df.columns.tolist())}\n\n"
            output += f"First {rows} rows:\n"
            output += df.head(rows).to_string()
            output += f"\n\nStatistics:\n{df.describe().to_string()}"
            
            return ToolResult(True, output)
        
        except ImportError:
            return ToolResult(False, "", "pandas not installed. Run: pip install pandas")
        except Exception as e:
            return ToolResult(False, "", str(e))


class ReadExcelTool(Tool):
    """Read Excel files"""
    
    def __init__(self, workspace_dir: str = None):
        self.workspace_dir = workspace_dir or os.getcwd()
    
    @property
    def name(self) -> str:
        return "read_excel"
    
    @property
    def description(self) -> str:
        return "Read an Excel file and show summary."
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Path to Excel file"},
                "sheet": {"type": "string", "description": "Sheet name (default: first)", "default": "0"}
            },
            "required": ["path"]
        }
    
    async def execute(self, path: str, sheet: str = "0", **kwargs) -> ToolResult:
        try:
            import pandas as pd
            
            file_path = Path(self.workspace_dir) / path
            if not file_path.exists():
                return ToolResult(False, "", f"File not found: {path}")
            
            # Parse sheet
            sheet_arg = int(sheet) if sheet.isdigit() else sheet
            df = pd.read_excel(file_path, sheet_name=sheet_arg)
            
            output = f"Excel: {path}\n"
            output += f"Rows: {len(df)}, Columns: {len(df.columns)}\n\n"
            output += f"Columns: {', '.join(df.columns.tolist())}\n\n"
            output += f"First 10 rows:\n{df.head(10).to_string()}"
            
            return ToolResult(True, output)
        
        except ImportError:
            return ToolResult(False, "", "pandas and openpyxl not installed. Run: pip install pandas openpyxl")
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
                "path": {"type": "string", "description": "Path to JSON file"},
                "max_depth": {"type": "integer", "description": "Max depth to display", "default": 3}
            },
            "required": ["path"]
        }
    
    async def execute(self, path: str, max_depth: int = 3, **kwargs) -> ToolResult:
        try:
            import json
            
            file_path = Path(self.workspace_dir) / path
            if not file_path.exists():
                return ToolResult(False, "", f"File not found: {path}")
            
            with open(file_path, 'r') as f:
                data = json.load(f)
            
            # Format JSON nicely
            formatted = json.dumps(data, indent=2, ensure_ascii=False)
            
            if len(formatted) > 10000:
                formatted = formatted[:10000] + "\n\n... (truncated)"
            
            return ToolResult(True, f"JSON: {path}\n\n{formatted}")
        
        except json.JSONDecodeError as e:
            return ToolResult(False, "", f"Invalid JSON: {str(e)}")
        except Exception as e:
            return ToolResult(False, "", str(e))


class ReadMarkdownTool(Tool):
    """Read Markdown files"""
    
    def __init__(self, workspace_dir: str = None):
        self.workspace_dir = workspace_dir or os.getcwd()
    
    @property
    def name(self) -> str:
        return "read_markdown"
    
    @property
    def description(self) -> str:
        return "Read a Markdown file."
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Path to Markdown file"}
            },
            "required": ["path"]
        }
    
    async def execute(self, path: str, **kwargs) -> ToolResult:
        try:
            file_path = Path(self.workspace_dir) / path
            if not file_path.exists():
                return ToolResult(False, "", f"File not found: {path}")
            
            content = file_path.read_text(encoding='utf-8')
            
            if len(content) > 20000:
                content = content[:20000] + "\n\n... (truncated)"
            
            return ToolResult(True, content)
        
        except Exception as e:
            return ToolResult(False, "", str(e))


class SummarizeDocumentTool(Tool):
    """Summarize a document using the LLM"""
    
    def __init__(self, workspace_dir: str = None):
        self.workspace_dir = workspace_dir or os.getcwd()
    
    @property
    def name(self) -> str:
        return "summarize_document"
    
    @property
    def description(self) -> str:
        return "Summarize a document (PDF, TXT, MD, etc.)."
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Path to document"}
            },
            "required": ["path"]
        }
    
    async def execute(self, path: str, **kwargs) -> ToolResult:
        try:
            file_path = Path(self.workspace_dir) / path
            if not file_path.exists():
                return ToolResult(False, "", f"File not found: {path}")
            
            # Read file based on extension
            ext = file_path.suffix.lower()
            
            if ext == '.pdf':
                import PyPDF2
                with open(file_path, 'rb') as f:
                    reader = PyPDF2.PdfReader(f)
                    text = "\n".join(page.extract_text() for page in reader.pages[:20])
            elif ext in ['.json']:
                text = file_path.read_text()[:10000]
            else:
                text = file_path.read_text()[:20000]
            
            return ToolResult(True, f"Document content ({len(text)} chars):\n\n{text[:5000]}...")
        
        except Exception as e:
            return ToolResult(False, "", str(e))
