"""
Ultimate AI Agent - Main Entry Point

Usage:
    python main.py                    # Start web UI
    python main.py --mode uncensored  # Start in uncensored mode
    python main.py --cli              # Start CLI mode
"""
import sys
from pathlib import Path

# Add current directory to path
sys.path.insert(0, str(Path(__file__).parent))

import argparse
import asyncio
import uvicorn

from core.config import Config
from api.server import create_app
from core.agent import Agent


def main():
    parser = argparse.ArgumentParser(description="Ultimate AI Agent")
    parser.add_argument("--host", default=Config.HOST, help="Host to bind")
    parser.add_argument("--port", type=int, default=Config.PORT, help="Port to bind")
    parser.add_argument("--mode", default="standard", 
                       choices=["standard", "uncensored", "coding", "creative", "research"],
                       help="Agent mode")
    parser.add_argument("--cli", action="store_true", help="Start CLI mode")
    parser.add_argument("--reload", action="store_true", help="Enable auto-reload")
    
    args = parser.parse_args()
    
    # Setup directories
    Config.setup_directories()
    
    if args.cli:
        # CLI mode
        asyncio.run(run_cli(args.mode))
    else:
        # Web UI mode
        print(f"""
╔═══════════════════════════════════════════════════════════╗
║              ULTIMATE AI AGENT v2.0                        ║
║     The Most Powerful Free AI Agent Ever Built             ║
╠═══════════════════════════════════════════════════════════╣
║                                                            ║
║  ✅ 10+ Free LLM Providers                                ║
║  ✅ 25+ Tools (including 15+ free APIs)                    ║
║  ✅ 3-Layer Memory System                                  ║
║                                                            ║
╠═══════════════════════════════════════════════════════════╣
║  Web UI:  http://localhost:{args.port}                      
║  Mode:    {args.mode}
╚═══════════════════════════════════════════════════════════╝
        """)
        
        app = create_app()
        uvicorn.run(app, host=args.host, port=args.port, reload=args.reload)


async def run_cli(mode: str):
    """Run in CLI mode"""
    print(f"""
╔═══════════════════════════════════════════════════════════╗
║              ULTIMATE AI AGENT - CLI Mode                  ║
╚═══════════════════════════════════════════════════════════╝

Mode: {mode}
Type 'exit' to quit, 'clear' to clear history, 'tools' to list tools
    """)
    
    agent = Agent(mode=mode)
    
    print(f"✅ Agent ready! Mode: {mode}")
    print(f"📦 Available tools: {len(agent.tools.list_tools())}")
    print()
    
    while True:
        try:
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
            
            if user_input.lower() == 'status':
                status = agent.get_status()
                print(f"\nMode: {status['mode']}")
                print(f"Tools: {len(status['tools'])}")
                print(f"Memory: {status['memory']}")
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
    main()
