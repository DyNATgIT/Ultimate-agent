# AI Agent System

A powerful AI agent system with tool use capabilities, similar to Arena.ai's Agent Mode.

## Features

- 🤖 **Multi-Provider Support**: Ollama (free/local), OpenAI, Anthropic
- 🛠️ **Rich Tool Set**: Bash, file operations, web search, image generation
- 📁 **Workspace Management**: Isolated file system for each session
- 💬 **Real-time Chat**: WebSocket-based streaming responses
- 🎨 **Modern UI**: Dark theme, responsive design
- 🔌 **Extensible**: Easy to add new tools and providers

## Quick Start

### Prerequisites

1. **Install Ollama** (free, local AI):
   ```bash
   curl -fsSL https://ollama.ai/install.sh | sh
   ```

2. **Pull a model**:
   ```bash
   ollama pull llama3.1
   ```

3. **Start Ollama**:
   ```bash
   ollama serve
   ```

### Installation

```bash
# Clone or navigate to the agent-system directory
cd agent-system

# Install dependencies
pip install -r requirements.txt
```

### Running

#### Web UI (Recommended)
```bash
python main.py
```
Then open http://localhost:8000 in your browser.

#### CLI Interface
```bash
python cli.py
```

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                      Web UI / CLI                            │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                    API Server (FastAPI)                       │
│  - REST API endpoints                                        │
│  - WebSocket for real-time chat                              │
│  - Session management                                        │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                   Agent Orchestrator                          │
│  - Manages conversation context                              │
│  - Handles tool execution loop                               │
│  - Streams responses                                         │
└─────────────────────────────────────────────────────────────┘
                              │
        ┌─────────────────────┼─────────────────────┐
        ▼                     ▼                     ▼
┌───────────────┐    ┌───────────────┐    ┌───────────────┐
│  LLM Provider │    │    Tools      │    │   Workspace   │
│  - Ollama     │    │  - Bash       │    │  - Files      │
│  - OpenAI     │    │  - File Ops   │    │  - Directory  │
│  - Anthropic  │    │  - Web Search │    │               │
└───────────────┘    └───────────────┘    └───────────────┘
```

## Tools

| Tool | Description |
|------|-------------|
| `bash` | Execute shell commands |
| `read_file` | Read file contents |
| `write_file` | Create/overwrite files |
| `edit_file` | Edit files (find & replace) |
| `list_files` | List workspace files |
| `web_search` | Search the web (DuckDuckGo) |
| `web_fetch` | Fetch web page content |
| `generate_image` | Generate images (requires API key) |
| `ask_user` | Ask clarifying questions |

## API Endpoints

### REST API
- `POST /api/chat` - Send a message (non-streaming)
- `POST /api/chat/stream` - Send a message (streaming)
- `GET /api/sessions` - List active sessions
- `GET /api/sessions/{id}` - Get session details
- `DELETE /api/sessions/{id}` - Delete session
- `POST /api/sessions/{id}/clear` - Clear session history
- `GET /api/workspace/{id}/files` - List workspace files
- `GET /api/workspace/{id}/file` - Read workspace file
- `GET /health` - Health check

### WebSocket
- `ws://localhost:8000/ws/{session_id}` - Real-time chat

## Configuration

### Environment Variables
```bash
# For OpenAI (optional)
export OPENAI_API_KEY="your-key"

# For Anthropic (optional)
export ANTHROPIC_API_KEY="your-key"
```

### Using Different Providers

```python
from core.agent import Agent

# Ollama (default, free)
agent = Agent.create(provider="ollama", model="llama3.1")

# OpenAI
agent = Agent.create(provider="openai", model="gpt-4o", api_key="your-key")

# Anthropic
agent = Agent.create(provider="anthropic", model="claude-sonnet-4-20250514", api_key="your-key")
```

## Adding Custom Tools

```python
from tools.base import Tool, ToolResult

class MyCustomTool(Tool):
    @property
    def name(self) -> str:
        return "my_tool"
    
    @property
    def description(self) -> str:
        return "Description of what the tool does"
    
    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "param1": {"type": "string", "description": "First parameter"}
            },
            "required": ["param1"]
        }
    
    async def execute(self, param1: str, **kwargs) -> ToolResult:
        # Your tool logic here
        return ToolResult(success=True, output="Result")

# Register the tool
agent.tools.register(MyCustomTool())
```

## Use Cases

- 💻 **Coding**: Write, debug, and run code
- 📊 **Data Analysis**: Process CSV files, create visualizations
- 🔍 **Research**: Search the web, fetch documentation
- 📝 **Content Creation**: Write articles, documentation
- 🛠️ **Automation**: Create scripts, automate tasks
- 🌐 **Web Development**: Build websites, APIs

## Comparison with Arena.ai Agent Mode

| Feature | This System | Arena.ai Agent Mode |
|---------|-------------|---------------------|
| Local Models | ✅ Ollama | ❌ Cloud only |
| Free to Use | ✅ Yes | ⚠️ Limited |
| Custom Tools | ✅ Easy | ❌ Fixed |
| Self-Hosted | ✅ Yes | ❌ No |
| API Access | ✅ Full | ✅ Yes |
| Multi-Provider | ✅ Yes | ✅ Yes |

## Development

### Project Structure
```
agent-system/
├── core/               # Core components
│   ├── agent.py       # High-level agent interface
│   ├── orchestrator.py # Agent loop logic
│   ├── llm.py         # LLM providers
│   └── context.py     # Conversation management
├── tools/             # Tool implementations
│   ├── base.py        # Base tool class
│   ├── bash.py        # Shell execution
│   ├── file_ops.py    # File operations
│   ├── web_search.py  # Web search
│   └── ...
├── api/               # API server
│   └── server.py      # FastAPI application
├── ui/                # Web interface
│   └── index.html     # Frontend
├── main.py            # Web server entry point
├── cli.py             # CLI entry point
└── requirements.txt   # Dependencies
```

## License

MIT License - Free for personal and commercial use.

## Support

For issues or questions:
1. Check the API docs at http://localhost:8000/docs
2. Review the code comments
3. Open an issue
