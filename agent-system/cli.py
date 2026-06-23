"""
CLI interface for the AI Agent System - With Uncensored Model Support
"""
import asyncio
import argparse
import sys
from core.agent import Agent


async def main():
    parser = argparse.ArgumentParser(description="AI Agent System CLI")
    parser.add_argument("--uncensored", "-u", action="store_true", 
                       help="Use uncensored model")
    parser.add_argument("--model", "-m", type=str, default=None,
                       help="Specific model name")
    parser.add_argument("--vram", type=int, default=8,
                       help="Available VRAM in GB (for auto-selection)")
    parser.add_argument("--use-case", type=str, default="general",
                       choices=["general", "coding", "creative", "research"],
                       help="Use case for model selection")
    parser.add_argument("--list-models", "-l", action="store_true",
                       help="List available uncensored models")
    
    args = parser.parse_args()
    
    # List models if requested
    if args.list_models:
        Agent.list_uncensored_models()
        return
    
    print("""
╔═══════════════════════════════════════════════════════════╗
║                   AI Agent System                         ║
║                   CLI Interface                            ║
╚═══════════════════════════════════════════════════════════╝

Type 'exit' or 'quit' to exit.
Type 'clear' to clear conversation history.
Type 'tools' to list available tools.
Type 'model' to show current model info.
    """)
    
    # Create agent
    print("Initializing agent...")
    print("Make sure Ollama is running: ollama serve\n")
    
    try:
        if args.uncensored:
            print("🔓 Using UNCENSORED model\n")
            agent = Agent.create_uncensored(
                model=args.model,
                vram_gb=args.vram,
                use_case=args.use_case
            )
        else:
            agent = Agent.create(
                provider="ollama",
                model=args.model or "llama3.1"
            )
            print(f"🔒 Using standard model: {args.model or 'llama3.1'}")
    except Exception as e:
        print(f"Error: {e}")
        print("\nMake sure Ollama is installed and running:")
        print("  1. Install: curl -fsSL https://ollama.ai/install.sh | sh")
        print("  2. Start: ollama serve")
        print("  3. Pull a model: ollama pull llama3.1")
        print("\nFor uncensored models:")
        print("  ollama pull dolphin-mistral")
        return
    
    print("\n✅ Agent ready! How can I help you?\n")
    
    while True:
        try:
            # Get user input
            user_input = input(">>> ").strip()
            
            if not user_input:
                continue

            if user_input.lower() in ('exit', 'quit'):
                print("Goodbye!")
                break
            
            if user_input.lower() == 'clear':
                agent.clear_history()
                print("History cleared.\n")
                continue
            
            if user_input.lower() == 'tools':
                print("\nAvailable tools:")
                for tool in agent.tools.list_tools():
                    print(f"  - {tool}")
                print()
                continue
            
            if user_input.lower() == 'model':
                print(f"\nModel info:")
                print(f"  Uncensored: {'Yes 🔓' if agent.uncensored else 'No 🔒'}")
                if agent.uncensored:
                    print(f"  System: Unrestricted")
                print()
                continue
            
            # Process message
            print("\n", end="", flush=True)
            
            async for token in agent.chat_stream(user_input):
                print(token, end="", flush=True)
            
            print("\n")
            
        except KeyboardInterrupt:
            print("\n\nInterrupted. Type 'exit' to quit.")
        except Exception as e:
            print(f"\nError: {e}\n")


if __name__ == "__main__":
    asyncio.run(main())
