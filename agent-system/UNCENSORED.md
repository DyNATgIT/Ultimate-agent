# Using Uncensored Models in AI Agent System

## Quick Start

### 1. Install Ollama & Pull an Uncensored Model

```bash
# Install Ollama
curl -fsSL https://ollama.ai/install.sh | sh

# Pull uncensored model (choose one)
ollama pull dolphin-mistral      # Best for coding (4.1GB)
ollama pull llama2-uncensored    # Most popular (3.8GB)
ollama pull dolphin-phi          # Smallest, fastest (2GB)
```

### 2. Run the Agent

#### Web UI
```bash
python main.py
```
Then select **🔓 Uncensored** from the mode dropdown.

#### CLI
```bash
# Uncensored mode
python cli.py --uncensored

# Specific model
python cli.py --uncensored --model dolphin-mistral

# Auto-select based on VRAM
python cli.py --uncensored --vram 8 --use-case coding

# List available models
python cli.py --list-models
```

---

## Available Uncensored Models

| Model | Size | Best For | Command |
|-------|------|----------|---------|
| **dolphin-mistral** | 7B (4.1GB) | Coding, General | `ollama pull dolphin-mistral` |
| **dolphin-mixtral** | 8x7B/8x22B | High Performance | `ollama pull dolphin-mixtral` |
| **llama2-uncensored** | 7B/70B | General, Creative | `ollama pull llama2-uncensored` |
| **dolphin-phi** | 2.7B | Low Resource | `ollama pull dolphin-phi` |
| **dolphincoder** | 7B/15B | Pure Coding | `ollama pull dolphincoder` |
| **wizard-vicuna-uncensored** | 7B-30B | General | `ollama pull wizard-vicuna-uncensored` |
| **qwen3.5-uncensored** | 4B-35B | Modern, Versatile | `ollama pull baytout3/qwen3.5-uncensored` |

---

## Usage Examples

### Python API

```python
from core.agent import Agent

# Create uncensored agent
agent = Agent.create_uncensored(model="dolphin-mistral")

# Auto-select based on hardware
agent = Agent.create_uncensored(vram_gb=8, use_case="coding")

# Chat
response = await agent.chat("Write a story about...")
```

### CLI

```bash
# Basic uncensored chat
python cli.py -u

# With specific model
python cli.py -u -m dolphin-mistral

# For coding tasks
python cli.py -u --use-case coding
```

---

## What's Different?

### Standard Models (🔒)
- Refuse certain requests
- Add disclaimers
- Safety filters active

### Uncensored Models (🔓)
- Follow all instructions
- No refusals or disclaimers
- No safety filters

---

## Recommended Models by Use Case

### For Coding
```bash
ollama pull dolphin-mistral
python cli.py -u -m dolphin-mistral
```

### For General Use
```bash
ollama pull llama2-uncensored
python cli.py -u -m llama2-uncensored
```

### For Low RAM (8GB or less)
```bash
ollama pull dolphin-phi
python cli.py -u -m dolphin-phi
```

### For Best Quality (if you have 16GB+ VRAM)
```bash
ollama pull dolphin-mixtral
python cli.py -u -m dolphin-mixtral
```

---

## Making Your Own Uncensored Model with Heretic

If you want to uncensor any model:

```bash
# Install Heretic
pip install -U heretic-llm

# Process a model
heretic Qwen/Qwen3.5-4B

# The output can be used with Ollama
```

---

## API Usage

```python
import httpx

# Standard mode
response = httpx.post("http://localhost:8000/api/chat", json={
    "message": "Hello!",
    "provider": "ollama",
    "model": "llama3.1",
    "uncensored": False
})

# Uncensored mode
response = httpx.post("http://localhost:8000/api/chat", json={
    "message": "Write a story about...",
    "provider": "ollama",
    "model": "dolphin-mistral",
    "uncensored": True
})
```

---

## Troubleshooting

### Model not found
```bash
# Check available models
ollama list

# Pull the model
ollama pull dolphin-mistral
```

### Out of memory
Use a smaller model:
```bash
ollama pull dolphin-phi  # Only 2GB
```

### Slow responses
- Use a smaller model
- Reduce context window
- Use GPU if available

---

## Resources

- [Heretic Project](https://heretic-project.org/) - Make any model uncensored
- [Ollama Uncensored Models](https://ollama.com/search?q=uncensored)
- [Dolphin Models](https://huggingface.co/cognitivecomputations)
