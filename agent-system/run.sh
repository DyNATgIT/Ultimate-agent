#!/bin/bash

# AI Agent System - Quick Start Script

echo "╔═══════════════════════════════════════════════════════════╗"
echo "║                   AI Agent System                         ║"
echo "║                   Setup & Launch                          ║"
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

# Check for models
MODELS=$(ollama list 2>/dev/null | tail -n +2)
if [ -z "$MODELS" ]; then
    echo ""
    echo "📥 No models found. Pulling llama3.1 (this may take a few minutes)..."
    ollama pull llama3.1
fi

echo "✅ Models available"
echo ""

# Install Python dependencies
echo "📦 Installing Python dependencies..."
pip install -r requirements.txt -q

echo ""
echo "🚀 Starting AI Agent System..."
echo ""
echo "   Web UI:  http://localhost:8000"
echo "   API:     http://localhost:8000/docs"
echo ""
echo "   Press Ctrl+C to stop"
echo ""

# Start the server
python3 main.py
