#!/bin/bash

# AI Agent System - Uncensored Mode Quick Start

echo "╔═══════════════════════════════════════════════════════════╗"
echo "║           AI Agent System - UNCENSORED MODE               ║"
echo "╚═══════════════════════════════════════════════════════════╝"
echo ""

# Check Python
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is required. Install it first."
    exit 1
fi

echo "✅ Python found: $(python3 --version)"

# Check/install Ollama
if ! command -v ollama &> /dev/null; then
    echo ""
    echo "⚠️  Ollama not found. Installing..."
    curl -fsSL https://ollama.ai/install.sh | sh
fi

echo "✅ Ollama found"

# Check if Ollama is running
if ! curl -s http://localhost:11434/api/tags > /dev/null 2>&1; then
    echo ""
    echo "Starting Ollama..."
    ollama serve &
    sleep 3
fi

echo "✅ Ollama is running"
echo ""

# Check for uncensored models
echo "📥 Checking for uncensored models..."
echo ""

UNCENSORED_MODELS=(
    "dolphin-mistral"
    "llama2-uncensored"
    "dolphin-phi"
)

AVAILABLE_MODELS=()
MISSING_MODELS=()

for model in "${UNCENSORED_MODELS[@]}"; do
    if ollama list 2>/dev/null | grep -q "$model"; then
        AVAILABLE_MODELS+=("$model")
        echo "  ✅ $model (installed)"
    else
        MISSING_MODELS+=("$model")
        echo "  ❌ $model (not installed)"
    fi
done

echo ""

if [ ${#AVAILABLE_MODELS[@]} -eq 0 ]; then
    echo "⚠️  No uncensored models found."
    echo ""
    echo "Would you like to install one? (y/n)"
    read -r response
    
    if [[ "$response" =~ ^[Yy]$ ]]; then
        echo ""
        echo "Select a model to install:"
        echo "  1) dolphin-mistral (4.1GB) - Best for coding"
        echo "  2) llama2-uncensored (3.8GB) - Most popular"
        echo "  3) dolphin-phi (2GB) - Smallest, fastest"
        echo ""
        read -p "Enter choice (1-3): " choice
        
        case $choice in
            1) ollama pull dolphin-mistral ;;
            2) ollama pull llama2-uncensored ;;
            3) ollama pull dolphin-phi ;;
            *) echo "Invalid choice"; exit 1 ;;
        esac
    else
        echo "Please install a model first:"
        echo "  ollama pull dolphin-mistral"
        exit 1
    fi
fi

echo ""
echo "🔓 Starting in UNCENSORED mode..."
echo ""

# Install Python dependencies
echo "📦 Installing Python dependencies..."
pip install -r requirements.txt -q

echo ""
echo "🚀 Starting AI Agent System (Uncensored)..."
echo ""
echo "   Web UI:  http://localhost:8000"
echo "   CLI:     python cli.py --uncensored"
echo ""
echo "   ⚠️  WARNING: Uncensored models have no safety filters!"
echo ""
echo "   Press Ctrl+C to stop"
echo ""

# Ask which mode to start
echo "Start in:"
echo "  1) Web UI (browser)"
echo "  2) CLI (terminal)"
echo ""
read -p "Enter choice (1-2): " mode_choice

case $mode_choice in
    1) python3 main.py ;;
    2) python3 cli.py --uncensored ;;
    *) python3 main.py ;;
esac
