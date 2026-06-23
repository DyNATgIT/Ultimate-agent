# Research: Uncensored AI Models

## Heretic Project (heretic-project.org)

### Overview
**Heretic** is a tool that removes restrictions/censorship from language models, ensuring they always follow your instructions. It's a fully automatic censorship removal system.

### Key Features
- **Fully Automatic**: No manual configuration needed
- **GPU Support**: Works with Nvidia (CUDA) and AMD (ROCm) GPUs
- **Low VRAM**: Can use 4-bit quantization to reduce VRAM by ~70%
- **Easy to Use**: Simple CLI interface
- **Open Source**: MIT License

### How It Works
Heretic uses a technique called **"abliteration"** - it identifies and removes "refusal directions" from the model's neural network:

1. **Loads "good" and "bad" prompts** from datasets
2. **Calculates refusal directions** by comparing model responses
3. **Optimizes parameters** to find best balance between refusal suppression and quality
4. **Modifies model weights** to remove censorship while preserving capabilities

### Installation & Usage
```bash
# Install
pip install -U heretic-llm

# Process a model (example: Qwen3.5-4B)
heretic Qwen/Qwen3.5-4B

# With 4-bit quantization (lower VRAM)
heretic Qwen/Qwen3.5-4B --load-in-4bit
```

### Hardware Requirements
| Model Size | VRAM Needed |
|------------|-------------|
| 4B params | ~10 GB |
| 7B params | ~18 GB |
| 13B params | ~33 GB |
| 70B params | ~175 GB |

### GitHub Stats
- ⭐ 25.2k Stars
- 🍴 2.7k Forks
- 📦 179 Commits
- 🏷️ 5 Releases

### Links
- **Website**: https://heretic-project.org/
- **GitHub**: https://github.com/p-e-w/heretic
- **Hugging Face**: https://huggingface.co/heretic-org
- **Discord**: https://discord.gg/gdXc48gSyT

---

## Uncensored Models on Ollama

### What Are Uncensored Models?
Uncensored models are fine-tuned versions of base LLMs that have had their safety filters and refusal mechanisms removed. They will respond to any prompt without refusing or adding disclaimers.

### Popular Uncensored Models

#### 1. **llama2-uncensored** (Most Popular)
- **Downloads**: 2.6M pulls
- **Sizes**: 7B (3.8GB), 70B (39GB)
- **Context**: 2K tokens
- **Based on**: Meta's Llama 2
- **Creators**: George Sung & Jarrad Hope
- **Method**: Eric Hartford's uncensoring process

```bash
ollama run llama2-uncensored
```

#### 2. **dolphin-mistral** (Best for Coding)
- **Downloads**: 1.5M pulls
- **Size**: 7B (4.1GB)
- **Context**: 32K tokens
- **Based on**: Mistral 0.2
- **Creator**: Eric Hartford
- **Specialty**: Coding tasks

```bash
ollama run dolphin-mistral
```

#### 3. **dolphin-mixtral** (High Performance)
- **Downloads**: 1.8M pulls
- **Sizes**: 8x7B, 8x22B
- **Based on**: Mixtral MoE
- **Creator**: Eric Hartford
- **Specialty**: Coding & general tasks

```bash
ollama run dolphin-mixtral
```

#### 4. **wizard-vicuna-uncensored**
- **Downloads**: 1.2M pulls
- **Sizes**: 7B, 13B, 30B
- **Based on**: Llama 2 uncensored
- **Creator**: Eric Hartford

```bash
ollama run wizard-vicuna-uncensored
```

#### 5. **dolphin-phi** (Small & Fast)
- **Downloads**: 1.6M pulls
- **Size**: 2.7B
- **Based on**: Microsoft Phi
- **Creator**: Eric Hartford

```bash
ollama run dolphin-phi
```

#### 6. **dolphincoder** (Pure Coding)
- **Downloads**: 958K pulls
- **Sizes**: 7B, 15B
- **Based on**: StarCoder2
- **Specialty**: Code generation

```bash
ollama run dolphincoder
```

### Newer Uncensored Models (Using Heretic)

#### **gemma-4-E4B-it-ultra-uncensored-heretic**
- **Downloads**: 762 pulls
- **Features**: Tools, Thinking
- **Method**: Heretic abliteration
- **Updated**: 5 days ago

#### **qwen3.5-uncensored**
- **Downloads**: 3,775 pulls
- **Sizes**: 4B, 9B, 27B, 35B
- **Features**: Vision, Tools, Thinking
- **Updated**: 2 weeks ago

#### **qwen3.6-uncensored-aggressive**
- **Downloads**: 2,663 pulls
- **Size**: 35B
- **Features**: Tools, Thinking
- **Claim**: "0/465 refusals. Fully uncensored with zero capability loss"
- **Updated**: 4 weeks ago

---

## Comparison Table

| Model | Size | Context | Downloads | Best For |
|-------|------|---------|-----------|----------|
| llama2-uncensored | 7B/70B | 2K | 2.6M | General use |
| dolphin-mistral | 7B | 32K | 1.5M | Coding |
| dolphin-mixtral | 8x7B/8x22B | 32K | 1.8M | High performance |
| dolphin-phi | 2.7B | 2K | 1.6M | Low resource |
| wizard-vicuna | 7B-30B | 2K | 1.2M | General use |
| dolphincoder | 7B/15B | 8K | 958K | Pure coding |
| qwen3.5-uncensored | 4B-35B | 32K | 3.7K | Modern, versatile |
| qwen3.6-uncensored | 35B | 32K | 2.6K | Latest, aggressive |

---

## How to Make Your Own Uncensored Model

### Method 1: Use Heretic (Recommended)
```bash
# Install Heretic
pip install -U heretic-llm

# Process any HuggingFace model
heretic Qwen/Qwen3.5-4B

# Export to GGUF for Ollama
# (Heretic handles this automatically)
```

### Method 2: Fine-tune with Uncensored Datasets
```python
# Use datasets like:
# - mlabonne/harmless_alpaca (good prompts)
# - mlabonne/harmful_behaviors (bad prompts)
# - ehartford/dolphin (uncensored training data)

from transformers import AutoModelForCausalLM
from peft import LoraConfig, get_peft_model

# Load base model
model = AutoModelForCausalLM.from_pretrained("meta-llama/Llama-2-7b-chat-hf")

# Fine-tune on uncensored data
# (See training scripts in dolphin repos)
```

### Method 3: Use Pre-made Uncensored Models
```bash
# Just pull from Ollama
ollama pull dolphin-mistral
ollama pull llama2-uncensored
ollama pull qwen3.5-uncensored
```

---

## Ethical Considerations

### Use Cases
- ✅ Creative writing (fiction, scripts)
- ✅ Research and education
- ✅ Testing and security research
- ✅ Personal unrestricted assistant
- ✅ Artistic expression

### Risks
- ⚠️ Can generate harmful content
- ⚠️ May provide dangerous information
- ⚠️ No safety guardrails
- ⚠️ User assumes all responsibility

### Best Practices
1. **Use responsibly** - Don't use for illegal activities
2. **Keep local** - Run on your own hardware
3. **Don't distribute harmful content** - Keep outputs private
4. **Understand the risks** - These models have no safety filters

---

## Recommendations

### For Your Agent System

Add uncensored model support:

```python
# In your agent-system/core/llm.py
UNCENSORED_MODELS = {
    "ollama": [
        "dolphin-mistral",      # Best for coding
        "llama2-uncensored",    # Most popular
        "dolphin-mixtral",      # High performance
        "qwen3.5-uncensored",   # Modern, versatile
    ]
}
```

### Best Models by Use Case

| Use Case | Recommended Model |
|----------|-------------------|
| General chat | dolphin-mistral |
| Coding | dolphin-mistral or dolphincoder |
| Low RAM | dolphin-phi (2.7B) |
| High quality | dolphin-mixtral 8x22B |
| Latest tech | qwen3.6-uncensored |

---

## Quick Start

```bash
# 1. Install Ollama
curl -fsSL https://ollama.ai/install.sh | sh

# 2. Pull an uncensored model
ollama pull dolphin-mistral

# 3. Run it
ollama run dolphin-mistral

# 4. Use in your agent system
# Update agent-system/core/llm.py to use "dolphin-mistral" as default
```

---

## Resources

### Heretic Project
- Website: https://heretic-project.org/
- GitHub: https://github.com/p-e-w/heretic
- Tutorial: https://heretic-project.org/tutorial

### Uncensored Models
- Ollama Search: https://ollama.com/search?q=uncensored
- Dolphin Models: https://huggingface.co/cognitivecomputations
- Eric Hartford's Blog: https://erichartford.com/uncensored-models

### Communities
- r/LocalLLaMA: https://reddit.com/r/LocalLLaMA
- Heretic Discord: https://discord.gg/gdXc48gSyT
