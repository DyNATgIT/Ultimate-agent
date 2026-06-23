#!/bin/bash

# Ultimate AI Agent - Quick Start Script

echo "╔═══════════════════════════════════════════════════════════╗"
echo "║              ULTIMATE AI AGENT v2.0                        ║"
echo "║     The Most Powerful Free AI Agent Ever Built             ║"
echo "╚═══════════════════════════════════════════════════════════╝"
echo ""

# Check Python
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is required"
    exit 1
fi
echo "✅ Python: $(python3 --version)"

# Check/install Ollama
if ! command -v ollama &> /dev/null; then
    echo ""
    echo "📥 Installing Ollama..."
    curl -fsSL https://ollama.ai/install.sh | sh
fi
echo "✅ Ollama installed"

# Check if Ollama is running
if ! curl -s http://localhost:11434/api/tags > /dev/null 2>&1; then
    echo "🔄 Starting Ollama..."
    ollama serve &
    sleep 3
fi
echo "✅ Ollama running"

# Check for models
echo ""
echo "📥 Checking models..."
MODELS=$(ollama list 2>/dev/null | tail -n +2)
if [ -z "$MODELS" ]; then
    echo "No models found. Pulling llama31..."
    ollama pull llama3.1
fi
echo "✅ Models available"

# Install dependencies
echo ""
echo "📦 Installing dependencies..."
pip install -r requirements.txt -q

# Start agent
echo ""
echo "🚀 Starting Ultimate AI Agent..."
echo ""
echo "   Web UI:  http://localhost:8000"
echo "   CLI:     python main.py --cli"
echo ""
echo "   Press Ctrl+C to stop"
echo ""

python3 main.py
