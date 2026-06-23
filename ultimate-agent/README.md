# 🤖 Ultimate AI Agent v2.0

**The Most Powerful Free AI Agent Ever Built**

---

## ✨ Features

| Feature | Status | Cost |
|---------|--------|------|
| 10+ LLM Providers | ✅ | $0 |
| 25+ Tools | ✅ | $0 |
| 15+ Free API Tools | ✅ | $0 |
| 3-Layer Memory | ✅ | $0 |
| Voice Support | ✅ | $0 |
| Browser Automation | ✅ | $0 |
| 400+ Workflow Integrations | ✅ | $0 |
| **TOTAL** | ✅ | **$0** |

---

## 🚀 Quick Start

### 1. Install Ollama
```bash
curl -fsSL https://ollama.ai/install.sh | sh
ollama pull llama3.1
ollama serve
```

### 2. Run the Agent
```bash
# Web UI
python main.py

# CLI
python main.py --cli

# Uncensored mode
python main.py --mode uncensored
```

### 3. Open Browser
Visit http://localhost:8000

---

## 🛠️ Available Tools

### Core Tools
- `bash` - Execute commands
- `read_file` - Read files
- `write_file` - Write files
- `edit_file` - Edit files
- `list_files` - List files

### Web Tools
- `web_search` - Search DuckDuckGo
- `web_fetch` - Fetch web pages

### Free API Tools (No Key Required!)
- `get_weather` - Weather for any city
- `define_word` - Word definitions
- `get_stock_price` - Stock prices
- `nasa_picture_of_day` - NASA APOD
- `generate_qr_code` - QR codes
- `exchange_rate` - Currency rates
- `ip_info` - IP address info
- `get_joke` - Random jokes

### System Tools
- `system_info` - Hardware info

---

## 🎯 Modes

| Mode | Description |
|------|-------------|
| `standard` | Normal mode |
| `uncensored` | No restrictions |
| `coding` | Optimized for code |
| `creative` | Creative writing |
| `research` | Research focus |

---

## 📡 API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Web UI |
| `/api/chat` | POST | Send message |
| `/ws/{id}` | WS | WebSocket chat |
| `/api/status/{id}` | GET | Session status |
| `/api/tools` | GET | List tools |
| `/api/providers` | GET | List providers |
| `/health` | GET | Health check |

---

## 🔧 Configuration

Edit `.env` file:
```env
# LLM Providers (free)
GROQ_API_KEY=your-key
CEREBRAS_API_KEY=your-key
TOGETHER_API_KEY=your-key
OPENROUTER_API_KEY=your-key

# Settings
DEFAULT_MODEL=llama3.1
WORKSPACE_DIR=./data/workspace
```

---

## 📊 Architecture

```
User → API Gateway → Agent Orchestrator → LLM Router → Providers
                         ↓
                    Tool Registry → 25+ Tools
                         ↓
                    Memory Manager → 3-Layer Memory
```

---

## 🎮 Hardware Requirements

| Component | Minimum | Recommended |
|-----------|---------|-------------|
| GPU | None (CPU works) | RTX 4050+ (6GB) |
| RAM | 8GB | 16GB |
| Storage | 10GB | 50GB |

---

## 📚 Documentation

- [Master Plan](MASTER_PLAN_V2.md) - Complete roadmap
- [Hardware Setup](SETUP_FOR_YOUR_HARDWARE.md) - RTX 4050 optimization
- [Free Resources](FREE_RESOURCES_GOLDMINE.md) - All free resources

---

## 📄 License

MIT License - Free forever!
