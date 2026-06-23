# Building an Arena.ai-like Agent Mode

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                      Frontend (Web UI)                       │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐    │
│  │  Chat UI │  │Workspace │  │  Tool    │  │  Model   │    │
│  │          │  │  Panel   │  │  Status  │  │ Selector │    │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘    │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                     Backend API Server                       │
│  ┌──────────────────────────────────────────────────────┐  │
│  │              Agent Orchestrator                       │  │
│  │  - Receives user messages                            │  │
│  │  - Manages conversation context                      │  │
│  │  - Routes to model provider                          │  │
│  │  - Processes tool calls                              │  │
│  │  - Returns responses                                 │  │
│  └──────────────────────────────────────────────────────┘  │
│                              │                               │
│  ┌───────────────────────────┼───────────────────────────┐  │
│  │                           ▼                           │  │
│  │  ┌─────────┐  ┌─────────┐  ┌─────────┐  ┌─────────┐│  │
│  │  │Web Search│  │  Bash   │  │File Ops │  │  Image  ││  │
│  │  │  Tool   │  │ Sandbox │  │  Tool   │  │   Gen   ││  │
│  │  └─────────┘  └─────────┘  └─────────┘  └─────────┘│  │
│  │                     Tool Layer                        │  │
│  └───────────────────────────────────────────────────────┘  │
│                              │                               │
│  ┌───────────────────────────┼───────────────────────────┐  │
│  │                           ▼                           │  │
│  │  ┌─────────────────────────────────────────────────┐ │  │
│  │  │           Sandbox / Container Environment        │ │  │
│  │  │  - Isolated filesystem                          │ │  │
│  │  │  - Bash execution                               │ │  │
│  │  │  - File read/write                              │ │  │
│  │  │  - Network access (for web tools)               │ │  │
│  │  └─────────────────────────────────────────────────┘ │  │
│  └───────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                    Model Provider Layer                       │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐   │
│  │  OpenAI  │  │ Anthropic│  │  Google  │  │  Custom  │   │
│  │   API    │  │   API    │  │   API    │  │  Models  │   │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘   │
└─────────────────────────────────────────────────────────────┘
```

## Core Components to Build

### 1. Tool Definitions (JSON Schema)

Each tool needs a schema that tells the LLM how to call it:

```json
{
  "tools": [
    {
      "name": "bash",
      "description": "Execute a bash command in the sandbox environment",
      "parameters": {
        "type": "object",
        "properties": {
          "command": {
            "type": "string",
            "description": "The bash command to execute"
          }
        },
        "required": ["command"]
      }
    },
    {
      "name": "write_file",
      "description": "Create or overwrite a file in the workspace",
      "parameters": {
        "type": "object",
        "properties": {
          "path": {
            "type": "string",
            "description": "Relative file path"
          },
          "content": {
            "type": "string",
            "description": "The file content"
          }
        },
        "required": ["path", "content"]
      }
    },
    {
      "name": "read_file",
      "description": "Read a file from the workspace",
      "parameters": {
        "type": "object",
        "properties": {
          "path": {
            "type": "string",
            "description": "Relative file path"
          }
        },
        "required": ["path"]
      }
    },
    {
      "name": "web_search",
      "description": "Search the web for information",
      "parameters": {
        "type": "object",
        "properties": {
          "query": {
            "type": "string",
            "description": "Search query"
          }
        },
        "required": ["query"]
      }
    },
    {
      "name": "ask_user",
      "description": "Ask the user a clarifying question",
      "parameters": {
        "type": "object",
        "properties": {
          "question": {
            "type": "string",
            "description": "The question to ask"
          },
          "options": {
            "type": "array",
            "items": {
              "type": "object",
              "properties": {
                "id": {"type": "string"},
                "label": {"type": "string"}
              }
            }
          }
        },
        "required": ["question"]
      }
    }
  ]
}
```

### 2. Agent Loop (Core Logic)

```python
import anthropic
from typing import List, Dict, Any

class AgentOrchestrator:
    def __init__(self, model_provider: str = "anthropic"):
        self.client = anthropic.Anthropic()
        self.conversation_history: List[Dict] = []
        self.tools = self._load_tools()
        self.sandbox = SandboxEnvironment()
    
    def _load_tools(self) -> List[Dict]:
        """Load tool definitions"""
        return [...]  # Tool schemas as shown above
    
    def process_message(self, user_message: str) -> str:
        """Main agent loop - processes user message and handles tool calls"""
        
        # Add user message to history
        self.conversation_history.append({
            "role": "user",
            "content": user_message
        })
        
        # Agent loop - continues until model stops calling tools
        while True:
            # Call the model
            response = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=8192,
                system=self._get_system_prompt(),
                messages=self.conversation_history,
                tools=self.tools
            )
            
            # Check if model wants to use a tool
            if response.stop_reason == "tool_use":
                # Extract tool call
                tool_use = next(
                    block for block in response.content 
                    if block.type == "tool_use"
                )
                
                # Execute the tool
                tool_result = self._execute_tool(
                    tool_use.name, 
                    tool_use.input
                )
                
                # Add assistant message and tool result to history
                self.conversation_history.append({
                    "role": "assistant",
                    "content": response.content
                })
                self.conversation_history.append({
                    "role": "user",
                    "content": [{
                        "type": "tool_result",
                        "tool_use_id": tool_use.id,
                        "content": tool_result
                    }]
                })
                
                # Continue the loop - model may call more tools
                continue
            
            else:
                # Model is done - extract final response
                final_response = next(
                    block.text for block in response.content 
                    if hasattr(block, "text")
                )
                
                # Add to history
                self.conversation_history.append({
                    "role": "assistant",
                    "content": response.content
                })
                
                return final_response
    
    def _execute_tool(self, tool_name: str, tool_input: Dict) -> str:
        """Execute a tool and return the result"""
        
        if tool_name == "bash":
            return self.sandbox.execute_command(tool_input["command"])
        
        elif tool_name == "write_file":
            return self.sandbox.write_file(
                tool_input["path"], 
                tool_input["content"]
            )
        
        elif tool_name == "read_file":
            return self.sandbox.read_file(tool_input["path"])
        
        elif tool_name == "web_search":
            return self._web_search(tool_input["query"])
        
        elif tool_name == "ask_user":
            # Return the question - frontend will handle this
            return json.dumps({
                "type": "clarification_needed",
                "question": tool_input["question"],
                "options": tool_input.get("options", [])
            })
        
        else:
            return f"Unknown tool: {tool_name}"
    
    def _get_system_prompt(self) -> str:
        """System prompt that guides agent behavior"""
        return """You are a helpful AI assistant with access to tools.

You can:
- Execute bash commands in a sandbox environment
- Read and write files in the workspace
- Search the web for information
- Ask the user clarifying questions
- Generate images (if available)

When given a task:
1. Break it down into steps
2. Use tools to accomplish each step
3. Verify your work
4. Report back with results

Always explain what you're doing and why. If you're unsure about something, 
ask the user for clarification before proceeding."""
```

### 3. Sandbox Environment

```python
import subprocess
import os
import tempfile
from pathlib import Path

class SandboxEnvironment:
    def __init__(self, workspace_dir: str = None):
        # Create isolated workspace
        if workspace_dir is None:
            workspace_dir = tempfile.mkdtemp(prefix="agent_workspace_")
        
        self.workspace_dir = Path(workspace_dir)
        self.workspace_dir.mkdir(parents=True, exist_ok=True)
    
    def execute_command(self, command: str, timeout: int = 120) -> str:
        """Execute bash command in sandbox"""
        try:
            result = subprocess.run(
                command,
                shell=True,
                cwd=self.workspace_dir,
                capture_output=True,
                text=True,
                timeout=timeout
            )
            
            output = ""
            if result.stdout:
                output += result.stdout
            if result.stderr:
                output += "\n[STDERR]\n" + result.stderr
            
            return output or "(no output)"
        
        except subprocess.TimeoutExpired:
            return f"Command timed out after {timeout} seconds"
        except Exception as e:
            return f"Error executing command: {str(e)}"
    
    def write_file(self, path: str, content: str) -> str:
        """Write content to a file"""
        file_path = self.workspace_dir / path
        
        # Create parent directories if needed
        file_path.parent.mkdir(parents=True, exist_ok=True)
        
        file_path.write_text(content)
        return f"Successfully wrote to {path}"
    
    def read_file(self, path: str) -> str:
        """Read content from a file"""
        file_path = self.workspace_dir / path
        
        if not file_path.exists():
            return f"File not found: {path}"
        
        return file_path.read_text()
    
    def list_files(self, path: str = ".") -> str:
        """List files in directory"""
        dir_path = self.workspace_dir / path
        
        if not dir_path.exists():
            return f"Directory not found: {path}"
        
        files = []
        for item in dir_path.iterdir():
            if item.is_dir():
                files.append(f"📁 {item.name}/")
            else:
                files.append(f"📄 {item.name}")
        
        return "\n".join(files) if files else "(empty directory)"
```

### 4. Web Search Tool

```python
import requests
from typing import List, Dict

class WebSearchTool:
    def __init__(self, api_key: str = None):
        self.api_key = api_key or os.getenv("SEARCH_API_KEY")
        # Using SerpAPI, Bing API, or similar
        self.base_url = "https://api.search.example.com/search"
    
    def search(self, query: str, num_results: int = 5) -> str:
        """Search the web and return results"""
        
        try:
            response = requests.get(
                self.base_url,
                params={
                    "q": query,
                    "num": num_results,
                    "api_key": self.api_key
                }
            )
            
            results = response.json().get("results", [])
            
            formatted_results = []
            for i, result in enumerate(results[:num_results], 1):
                formatted_results.append(
                    f"{i}. **{result['title']}**\n"
                    f"   URL: {result['url']}\n"
                    f"   {result['snippet']}\n"
                )
            
            return "\n".join(formatted_results)
        
        except Exception as e:
            return f"Search error: {str(e)}"
```

### 5. Frontend (React Example)

```jsx
// AgentChat.jsx
import React, { useState, useRef, useEffect } from 'react';

const AgentChat = () => {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [workspaceFiles, setWorkspaceFiles] = useState([]);
  const messagesEndRef = useRef(null);

  const sendMessage = async () => {
    if (!input.trim() || isLoading) return;

    const userMessage = { role: 'user', content: input };
    setMessages(prev => [...prev, userMessage]);
    setInput('');
    setIsLoading(true);

    try {
      const response = await fetch('/api/agent/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: input })
      });

      const data = await response.json();
      
      // Add assistant response
      setMessages(prev => [...prev, {
        role: 'assistant',
        content: data.response,
        toolsUsed: data.tools_used
      }]);

      // Update workspace files if changed
      if (data.workspace_updated) {
        fetchWorkspaceFiles();
      }
    } catch (error) {
      setMessages(prev => [...prev, {
        role: 'error',
        content: 'Failed to get response'
      }]);
    } finally {
      setIsLoading(false);
    }
  };

  const fetchWorkspaceFiles = async () => {
    const response = await fetch('/api/agent/workspace/files');
    const files = await response.json();
    setWorkspaceFiles(files);
  };

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  return (
    <div className="agent-container">
      {/* Chat Area */}
      <div className="chat-area">
        <div className="messages">
          {messages.map((msg, i) => (
            <div key={i} className={`message ${msg.role}`}>
              <div className="content">{msg.content}</div>
              {msg.toolsUsed && (
                <div className="tools-badge">
                  Used: {msg.toolsUsed.join(', ')}
                </div>
              )}
            </div>
          ))}
          {isLoading && (
            <div className="message assistant loading">
              <div className="typing-indicator">● ● ●</div>
            </div>
          )}
          <div ref={messagesEndRef} />
        </div>
        
        <div className="input-area">
          <textarea
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyPress={(e) => e.key === 'Enter' && !e.shiftKey && sendMessage()}
            placeholder="Describe your task..."
            disabled={isLoading}
          />
          <button onClick={sendMessage} disabled={isLoading}>
            Send
          </button>
        </div>
      </div>

      {/* Workspace Panel */}
      <div className="workspace-panel">
        <h3>Workspace</h3>
        <div className="file-list">
          {workspaceFiles.map((file, i) => (
            <div key={i} className="file-item">
              {file.type === 'directory' ? '📁' : '📄'} {file.name}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

export default AgentChat;
```

### 6. API Server (FastAPI)

```python
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
import uuid

app = FastAPI()

# Store sessions
sessions = {}

class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = None

class ChatResponse(BaseModel):
    response: str
    session_id: str
    tools_used: List[str]
    workspace_updated: bool

@app.post("/api/agent/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    # Get or create session
    session_id = request.session_id or str(uuid.uuid4())
    
    if session_id not in sessions:
        sessions[session_id] = AgentOrchestrator()
    
    agent = sessions[session_id]
    
    try:
        response = agent.process_message(request.message)
        
        return ChatResponse(
            response=response,
            session_id=session_id,
            tools_used=agent.get_last_tools_used(),
            workspace_updated=agent.workspace_was_modified()
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/agent/workspace/files")
async def list_workspace_files(session_id: str):
    if session_id not in sessions:
        raise HTTPException(status_code=404, detail="Session not found")
    
    agent = sessions[session_id]
    return agent.sandbox.list_files()
```

## Key Design Decisions

### 1. **Tool Choice Strategy**
Let the LLM decide when to use tools (don't force it):

```python
# In API call - let model decide
response = client.messages.create(
    model="claude-sonnet-4-20250514",
    messages=messages,
    tools=tools,
    # Don't set tool_choice - let model decide naturally
)
```

### 2. **Conversation Context Management**
Keep full conversation history for context:

```python
# Always include full history
messages = [
    {"role": "system", "content": system_prompt},
    *conversation_history,  # All previous messages
    {"role": "user", "content": current_message}
]
```

### 3. **Error Handling**
Gracefully handle tool failures:

```python
def _execute_tool(self, tool_name: str, tool_input: Dict) -> str:
    try:
        # Execute tool
        result = self._run_tool(tool_name, tool_input)
        return result
    except Exception as e:
        # Return error to model so it can recover
        return f"Tool error: {str(e)}. Please try a different approach."
```

### 4. **Streaming Responses**
For better UX, stream responses:

```python
# Use streaming API
with client.messages.stream(
    model="claude-sonnet-4-20250514",
    messages=messages,
    tools=tools
) as stream:
    for text in stream.text_stream:
        yield text  # Send to frontend incrementally
```

## Arena-Specific Features to Add

### 1. **Random Model Routing** (for benchmarking)

```python
import random

MODELS = [
    "claude-sonnet-4-20250514",
    "gpt-4o",
    "gemini-2.0-flash",
    "qwen-max"
]

def get_random_model():
    return random.choice(MODELS)

# In session creation
model = get_random_model()
sessions[session_id] = AgentOrchestrator(model=model)
```

### 2. **Performance Tracking**

```python
class SessionMetrics:
    def __init__(self):
        self.start_time = time.time()
        self.tool_calls = 0
        self.tokens_used = 0
        self.user_satisfaction = None  # Collected later
    
    def record_tool_call(self):
        self.tool_calls += 1
    
    def to_dict(self):
        return {
            "duration": time.time() - self.start_time,
            "tool_calls": self.tool_calls,
            "tokens_used": self.tokens_used,
            "satisfaction": self.user_satisfaction
        }
```

### 3. **Workspace Persistence**

```python
# Save workspace to disk for later access
def save_workspace(session_id: str, workspace_dir: str):
    """Persist workspace files"""
    source = Path(workspace_dir)
    destination = Path(f"workspaces/{session_id}")
    
    if destination.exists():
        shutil.rmtree(destination)
    
    shutil.copytree(source, destination)
```

## Recommended Tech Stack

| Component | Technology |
|-----------|-----------|
| **Frontend** | React/Next.js, TypeScript |
| **Backend** | FastAPI (Python) or Express (Node.js) |
| **Sandbox** | Docker containers or Firecracker microVMs |
| **Model APIs** | Anthropic, OpenAI, Google AI |
| **Web Search** | SerpAPI, Bing API, or Brave Search |
| **Storage** | PostgreSQL + Redis (for sessions) |
| **Deployment** | AWS/GCP with container orchestration |

## Next Steps

1. **Start simple** - Build basic chat + one tool (bash)
2. **Add tools incrementally** - File ops, then web search, etc.
3. **Implement sandboxing** - Isolate execution environment
4. **Add frontend** - React UI with workspace panel
5. **Scale** - Add model routing, metrics, persistence

## References

- [Anthropic Tool Use Docs](https://docs.anthropic.com/claude/docs/tool-use)
- [OpenAI Function Calling](https://platform.openai.com/docs/guides/function-calling)
- [Arena.ai Agent Mode Blog](https://arena.ai/blog/agent-mode/)
