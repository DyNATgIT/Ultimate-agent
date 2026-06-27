"""
Ultimate AI Agent - Main Entry Point

Usage:
    python main.py                    # Start web UI
    python main.py --mode uncensored  # Start in uncensored mode
    python main.py --cli              # Start CLI mode
    python main.py --telegram         # Start Telegram bot
    python main.py --discord          # Start Discord bot
"""
import sys
from pathlib import Path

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
                       choices=["standard", "uncensored", "coding", "creative", "research", "project"],
                       help="Agent mode")
    parser.add_argument("--cli", action="store_true", help="Start CLI mode")
    parser.add_argument("--telegram", action="store_true", help="Start Telegram bot")
    parser.add_argument("--discord", action="store_true", help="Start Discord bot")
    parser.add_argument("--reload", action="store_true", help="Enable auto-reload")
    
    args = parser.parse_args()
    
    Config.setup_directories()
    
    if args.telegram:
        asyncio.run(run_telegram(args.mode))
    elif args.discord:
        asyncio.run(run_discord(args.mode))
    elif args.cli:
        asyncio.run(run_cli(args.mode))
    else:
        print(f"""
╔═══════════════════════════════════════════════════════════╗
║              ULTIMATE AI AGENT v3.0                        ║
║     The Most Powerful Free AI Agent Ever Built             ║
╠═══════════════════════════════════════════════════════════╣
║                                                            ║
║  Features:                                                 ║
║  ✅ 10+ Free LLM Providers                                ║
║  ✅ 40+ Tools (browser, docs, APIs)                        ║
║  ✅ Memory + Skills + User Modeling                        ║
║  ✅ Voice Support (Kokoro + Whisper)                       ║
║  ✅ Telegram & Discord Bots                                ║
║  ✅ Dashboard                                              ║
║                                                            ║
╠═══════════════════════════════════════════════════════════╣
║  Web UI:  http://localhost:{args.port}                      
║  Dashboard: http://localhost:{args.port}/dashboard
║  Mode:    {args.mode}
╚═══════════════════════════════════════════════════════════╝
        """)
        
        app = create_app()
        uvicorn.run(app, host=args.host, port=args.port, reload=args.reload)


async def run_telegram(mode: str):
    """Run Telegram bot"""
    import os
    
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    
    if not token:
        print("TELEGRAM_BOT_TOKEN not set!")
        return
    
    from integrations.telegram_bot import TelegramBot
    
    agent = Agent(mode=mode)
    bot = TelegramBot(agent, token)
    await bot.start()


async def run_discord(mode: str):
    """Run Discord bot"""
    import os
    
    token = os.getenv("DISCORD_BOT_TOKEN")
    
    if not token:
        print("DISCORD_BOT_TOKEN not set!")
        return
    
    from integrations.discord_bot import DiscordBot
    
    agent = Agent(mode=mode)
    bot = DiscordBot(agent, token)
    await bot.start()


async def run_cli(mode: str):
    """Run in CLI mode"""
    agent = Agent(mode=mode)
    
    print(f"Agent ready! Mode: {mode}")
    print(f"Tools: {len(agent.tools.list_tools())}")
    print("Type 'exit' to quit")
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
                print("Cleared.\n")
                continue
            
            if user_input.lower() == 'tools':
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
            
            # Handle 'set mode <mode>' command
            if user_input.lower().startswith('set mode '):
                new_mode = user_input.lower().split('set mode ')[1].strip()
                allowed = ['standard', 'uncensored', 'coding', 'creative', 'research', 'project']
                if new_mode in allowed:
                    agent.set_mode(new_mode)
                    print(f"Mode changed to: {new_mode}\n")
                else:
                    print(f"Unknown mode: {new_mode}. Available: {', '.join(allowed)}\n")
                continue
            
            # Handle 'set mode' without argument
            if user_input.lower() == 'set mode':
                print(f"Current mode: {agent.mode}")
                print(f"Available: standard, uncensored, coding, creative, research, project\n")
                continue
            
            response = await agent.chat(user_input)
            print(f"\n{response}\n")
            
        except KeyboardInterrupt:
            print("\nType 'exit' to quit.")
        except Exception as e:
            print(f"Error: {e}\n")


if __name__ == "__main__":
    main()
