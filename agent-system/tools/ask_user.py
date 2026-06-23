"""
Ask user tool - Request clarification from the user
"""
from typing import Any, Dict, List, Optional
from .base import Tool, ToolResult


class AskUserTool(Tool):
    """Ask the user a clarifying question"""
    
    @property
    def name(self) -> str:
        return "ask_user"
    
    @property
    def description(self) -> str:
        return """Ask the user a clarifying question when you need more information or when the request is ambiguous.
Use this before making assumptions that could lead to incorrect results.
The question will be presented to the user and their response will be returned."""
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "question": {
                    "type": "string",
                    "description": "The question to ask the user"
                },
                "options": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "id": {"type": "string"},
                            "label": {"type": "string"},
                            "description": {"type": "string"}
                        },
                        "required": ["id", "label"]
                    },
                    "description": "Optional predefined options for the user to choose from"
                },
                "allow_custom": {
                    "type": "boolean",
                    "description": "Whether the user can provide a custom response (default: true)",
                    "default": True
                }
            },
            "required": ["question"]
        }
    
    async def execute(
        self, 
        question: str, 
        options: Optional[List[Dict]] = None,
        allow_custom: bool = True,
        user_response: Optional[str] = None,
        **kwargs
    ) -> ToolResult:
        # If user_response is provided, return it directly
        if user_response is not None:
            return ToolResult(
                success=True,
                output=user_response,
                metadata={"user_response": user_response}
            )
        
        # Otherwise, return the question for the UI to display
        question_data = {
            "type": "clarification_needed",
            "question": question,
            "options": options or [],
            "allow_custom": allow_custom
        }
        
        return ToolResult(
            success=True,
            output=f"Question for user: {question}",
            metadata=question_data
        )
