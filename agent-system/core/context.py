"""
Conversation context management
"""
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
import json
import time


@dataclass
class ToolCall:
    """Represents a tool call made by the agent"""
    id: str
    name: str
    arguments: Dict[str, Any]
    result: Optional[str] = None
    success: bool = True
    duration_ms: float = 0


@dataclass
class ConversationMessage:
    """A message in the conversation"""
    role: str
    content: str
    tool_calls: Optional[List[ToolCall]] = None
    timestamp: float = field(default_factory=time.time)
    metadata: Optional[Dict[str, Any]] = None


class ConversationContext:
    """Manages conversation history and context"""
    
    def __init__(self, max_messages: int = 100):
        self.messages: List[ConversationMessage] = []
        self.max_messages = max_messages
        self.total_tokens_used = 0
        self.tools_used: List[str] = []
        self.files_created: List[str] = []
        self.files_modified: List[str] = []
    
    def add_user_message(self, content: str, metadata: Dict = None):
        """Add a user message"""
        self.messages.append(ConversationMessage(
            role="user",
            content=content,
            metadata=metadata
        ))
        self._trim_if_needed()
    
    def add_assistant_message(
        self, 
        content: str, 
        tool_calls: Optional[List[ToolCall]] = None,
        metadata: Dict = None
    ):
        """Add an assistant message"""
        self.messages.append(ConversationMessage(
            role="assistant",
            content=content,
            tool_calls=tool_calls,
            metadata=metadata
        ))
        
        # Track tools used
        if tool_calls:
            for tc in tool_calls:
                self.tools_used.append(tc.name)
        
        self._trim_if_needed()
    
    def add_tool_results(self, tool_calls: List[ToolCall]):
        """Add tool results as a user message"""
        # Format tool results for the LLM
        content_parts = []
        for tc in tool_calls:
            if tc.success:
                content_parts.append(f"Tool '{tc.name}' result:\n{tc.result}")
            else:
                content_parts.append(f"Tool '{tc.name}' error:\n{tc.result}")
        
        self.messages.append(ConversationMessage(
            role="user",
            content="\n\n".join(content_parts),
            metadata={"type": "tool_results", "tool_calls": [
                {"name": tc.name, "success": tc.success} for tc in tool_calls
            ]}
        ))
        self._trim_if_needed()
    
    def get_messages_for_llm(self) -> List[Dict[str, str]]:
        """Get messages formatted for LLM API"""
        return [
            {"role": msg.role, "content": msg.content}
            for msg in self.messages
            if msg.role in ("user", "assistant")
        ]
    
    def get_last_assistant_message(self) -> Optional[str]:
        """Get the last assistant message"""
        for msg in reversed(self.messages):
            if msg.role == "assistant":
                return msg.content
        return None
    
    def clear(self):
        """Clear conversation history"""
        self.messages.clear()
        self.total_tokens_used = 0
        self.tools_used.clear()
        self.files_created.clear()
        self.files_modified.clear()
    
    def _trim_if_needed(self):
        """Remove old messages if we exceed max"""
        while len(self.messages) > self.max_messages:
            self.messages.pop(0)
    
    def to_dict(self) -> Dict[str, Any]:
        """Export context as dictionary"""
        return {
            "messages": [
                {
                    "role": msg.role,
                    "content": msg.content,
                    "timestamp": msg.timestamp,
                    "tool_calls": [
                        {
                            "name": tc.name,
                            "success": tc.success,
                            "duration_ms": tc.duration_ms
                        }
                        for tc in (msg.tool_calls or [])
                    ] if msg.tool_calls else None
                }
                for msg in self.messages
            ],
            "stats": {
                "total_messages": len(self.messages),
                "total_tokens": self.total_tokens_used,
                "tools_used": list(set(self.tools_used)),
                "files_created": self.files_created,
                "files_modified": self.files_modified
            }
        }
    
    def get_summary(self) -> str:
        """Get a summary of the conversation"""
        return f"""
Conversation Summary:
- Total messages: {len(self.messages)}
- Tools used: {', '.join(set(self.tools_used)) or 'None'}
- Files created: {len(self.files_created)}
- Files modified: {len(self.files_modified)}
"""
