# Personal AI Setup Guide

## Best Options for Personal Use

### Option 1: Run Models Locally (Free, Private)

**Easiest Setup - Ollama:**
```bash
# Install Ollama (Mac/Linux/Windows)
curl -fsSL https://ollama.ai/install.sh | sh

# Run a model
ollama run llama3.1        # 8B params, fast
ollama run llama3.1:70b    # 70B params, better quality
ollama run mistral         # 7B params, fast
ollama run codellama       # For coding tasks
ollama run phi3            # Microsoft's small model
```

**Alternative - LM Studio:**
- Download from [lmstudio.ai](https://lmstudio.ai)
- GUI interface, very beginner-friendly
- One-click model downloads
- Works on Mac, Windows, Linux

### Option 2: Fine-Tune for Your Needs

**When to fine-tune:**
- You have specific domain knowledge (medical, legal, coding style)
- You want the AI to learn your writing style
- You need specialized responses for your workflow

**Easy fine-tuning with Unsloth:**
```python
# Install
pip install unsloth

# Fine-tune Llama 3.1 8B on your data
from unsloth import FastLanguageModel

# Load model
model, tokenizer = FastLanguageModel.from_pretrained(
    model_name="unsloth/llama-3-8b-bnb-4bit",
    max_seq_length=2048,
    load_in_4bit=True,
)

# Add LoRA adapters
model = FastLanguageModel.get_peft_model(
    model,
    r=16,
    target_modules=["q_proj", "k_proj", "v_proj", "o_proj"],
    lora_alpha=16,
    lora_dropout=0,
)

# Your training data format
training_data = [
    {"input": "How do I...", "output": "You should..."},
    # Add your examples
]

# Train
from trl import SFTTrainer
trainer = SFTTrainer(
    model=model,
    train_dataset=dataset,
    max_seq_length=2048,
    args=TrainingArguments(
        per_device_train_batch_size=2,
        num_train_epochs=3,
        learning_rate=2e-4,
    ),
)
trainer.train()

# Save your model
model.save_pretrained("my-personal-ai")
```

### Option 3: Use APIs (Easiest, Pay Per Use)

**If you want top quality without local hardware:**
```python
import anthropic

client = anthropic.Anthropic(api_key="your-key")

# Use Claude
response = client.messages.create(
    model="claude-sonnet-4-20250514",
    max_tokens=1024,
    messages=[{"role": "user", "content": "Hello!"}]
)
```

---

## Hardware Requirements

### For Running Locally:

| Model Size | RAM Needed | GPU (Optional) | Speed |
|------------|-----------|----------------|-------|
| 7B params | 8 GB | Any GPU helps | Fast |
| 13B params | 16 GB | 8GB+ VRAM | Medium |
| 34B params | 32 GB | 16GB+ VRAM | Slower |
| 70B params | 64 GB | 24GB+ VRAM | Slow |

**Minimum specs:**
- **CPU only**: 16GB RAM, modern CPU (works, but slower)
- **With GPU**: NVIDIA GPU with 8GB+ VRAM (much faster)
- **Mac**: M1/M2/M3 with 16GB+ RAM works great

---

## My Recommendation for You

### Step 1: Start with Ollama (5 minutes)
```bash
# Install
curl -fsSL https://ollama.ai/install.sh | sh

# Try different models
ollama run llama3.1          # General purpose
ollama run codellama         # Coding
ollama run mistral           # Fast, good quality
ollama run phi3              # Small, efficient

# Use API locally
curl http://localhost:11434/api/generate -d '{
  "model": "llama3.1",
  "prompt": "Hello, how are you?"
}'
```

### Step 2: Build Your Personal Assistant
```python
# Simple personal AI assistant
import requests

class PersonalAI:
    def __init__(self, model="llama3.1"):
        self.model = model
        self.base_url = "http://localhost:11434"
        self.history = []
    
    def chat(self, message):
        self.history.append({"role": "user", "content": message})
        
        response = requests.post(f"{self.base_url}/api/chat", json={
            "model": self.model,
            "messages": self.history,
            "stream": False
        })
        
        reply = response.json()["message"]["content"]
        self.history.append({"role": "assistant", "content": reply})
        
        return reply

# Use it
ai = PersonalAI()
print(ai.chat("Help me write an email to my boss"))
print(ai.chat("Make it more formal"))
```

### Step 3: Add Tools (Like Arena.ai)
```python
import json
import subprocess

class PersonalAgent(PersonalAI):
    def __init__(self):
        super().__init__()
        self.tools = {
            "run_command": self.run_command,
            "read_file": self.read_file,
            "write_file": self.write_file,
        }
    
    def run_command(self, command):
        result = subprocess.run(command, shell=True, capture_output=True, text=True)
        return result.stdout + result.stderr
    
    def read_file(self, path):
        with open(path, 'r') as f:
            return f.read()
    
    def write_file(self, path, content):
        with open(path, 'w') as f:
            f.write(content)
        return f"Written to {path}"
    
    def chat_with_tools(self, message):
        # Ask model if it needs tools
        tool_prompt = f"""
        You have these tools: {list(self.tools.keys())}
        
        User message: {message}
        
        If you need a tool, respond with JSON:
        {{"tool": "tool_name", "args": {{"param": "value"}}}}
        
        If no tool needed, just respond normally.
        """
        
        response = self.chat(tool_prompt)
        
        # Try to parse as tool call
        try:
            tool_call = json.loads(response)
            if "tool" in tool_call:
                result = self.tools[tool_call["tool"]](**tool_call["args"])
                return self.chat(f"Tool result: {result}")
        except:
            pass
        
        return response

# Use it
agent = PersonalAgent()
print(agent.chat_with_tools("What files are in my home directory?"))
print(agent.chat_with_tools("Create a todo.txt file"))
```

---

## Quick Start (Takes 5 Minutes)

### Mac/Linux:
```bash
# 1. Install Ollama
curl -fsSL https://ollama.ai/install.sh | sh

# 2. Run a model
ollama run llama3.1

# 3. Start chatting!
```

### Windows:
1. Download from [ollama.ai](https://ollama.ai)
2. Install and run
3. Open terminal: `ollama run llama3.1`

### With GUI (Easier):
1. Download [LM Studio](https://lmstudio.ai)
2. Browse and download models
3. Click "Start Chat"

---

## Next Steps

Once you have a local model running:

1. **Customize the system prompt** - Make it your personal assistant
2. **Add tools** - File access, web search, commands
3. **Fine-tune** - Train on your own data for specialized tasks
4. **Build a UI** - Create a nice interface (or use existing ones)

---

## Useful Resources

- [Ollama](https://ollama.ai) - Easiest way to run models locally
- [LM Studio](https://lmstudio.ai) - GUI for local models
- [Open WebUI](https://github.com/open-webui/open-webui) - ChatGPT-like UI for local models
- [Hugging Face](https://huggingface.co/models) - Download models
- [Unsloth](https://github.com/unslothai/unsloth) - Fast fine-tuning
