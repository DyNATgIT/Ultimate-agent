"""
Discord Bot Integration

Chat with your AI agent on Discord!

Setup:
1. Go to https://discord.com/developers
2. Create a new application
3. Go to Bot section
4. Create a bot and copy the token
5. Add to .env: DISCORD_BOT_TOKEN=your_token
6. Run: python main.py --discord
"""
import os
import sys
import asyncio
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from core.agent import Agent
from core.config import Config

# Import discord modules
try:
    import discord
    from discord.ext import commands
    DISCORD_AVAILABLE = True
except ImportError:
    DISCORD_AVAILABLE = False
    print("⚠️ discord.py not installed. Run: pip install discord.py")


class DiscordBot:
    """
    Discord bot for the Ultimate AI Agent
    """
    
    def __init__(self, agent: Agent, token: str):
        self.agent = agent
        self.token = token
        self.bot = None
    
    async def start(self):
        """Start the Discord bot"""
        if not DISCORD_AVAILABLE:
            print("❌ Cannot start Discord bot - discord.py not installed")
            print("   Run: pip install discord.py")
            return
        
        # Create bot with intents
        intents = discord.Intents.default()
        intents.message_content = True
        self.bot = commands.Bot(command_prefix='!', intents=intents)
        
        # Register events
        @self.bot.event
        async def on_ready():
            print(f"🤖 Discord bot logged in as {self.bot.user}")
            print(f"   Agent: {self.agent.llm.get_status()['current_model']}")
            print(f"   Mode: {self.agent.mode}")
            print()
            print("   Invite your bot to a server:")
            print(f"   https://discord.com/api/oauth2/authorize?client_id={self.bot.user.id}&permissions=2048&scope=bot")
            print()
            print("   Press Ctrl+C to stop")
        
        @self.bot.event
        async def on_message(message):
            # Ignore bot's own messages
            if message.author == self.bot.user:
                return
            
            # Process commands first
            await self.bot.process_commands(message)
            
            # If mentioned, respond
            if self.bot.user in message.mentions:
                content = message.content.replace(f'<@{self.bot.user.id}>', '').strip()
                
                if content:
                    await self.handle_mention(message, content)
        
        # Register commands
        @self.bot.command(name='start')
        async def cmd_start(ctx):
            await ctx.send(
                "🤖 **Welcome to Ultimate AI Agent!**\n\n"
                "I'm your personal AI assistant with access to tools.\n\n"
                "**Commands:**\n"
                "!help - Show commands\n"
                "!clear - Clear conversation\n"
                "!status - Show agent status\n"
                "!mode [mode] - Change mode\n"
                "!tools - List available tools\n\n"
                "**Mention me to chat!**"
            )
        
        @self.bot.command(name='agenthelp')
        async def cmd_help(ctx):
            await ctx.send(
                "🤖 **Available Commands:**\n\n"
                "!start - Welcome message\n"
                "!agenthelp - Show this help\n"
                "!clear - Clear conversation history\n"
                "!status - Show agent status\n"
                "!mode [standard|uncensored|coding|creative] - Change mode\n"
                "!tools - List available tools\n\n"
                "**How to use:**\n"
                "Mention me (@bot) with your message to chat!"
            )
        
        @self.bot.command(name='clear')
        async def cmd_clear(ctx):
            self.agent.clear_history()
            await ctx.send("✅ Conversation cleared!")
        
        @self.bot.command(name='status')
        async def cmd_status(ctx):
            status = self.agent.get_status()
            
            embed = discord.Embed(title="📊 Agent Status", color=0x3b82f6)
            embed.add_field(name="Mode", value=status['mode'], inline=True)
            embed.add_field(name="Model", value=status['llm']['current_model'], inline=True)
            embed.add_field(name="Messages", value=status['conversation']['messages'], inline=True)
            embed.add_field(name="Tools Used", value=status['conversation']['total_tool_calls'], inline=True)
            embed.add_field(name="Skills", value=status['skills']['total_skills'], inline=True)
            
            await ctx.send(embed=embed)
        
        @self.bot.command(name='mode')
        async def cmd_mode(ctx, mode: str = None):
            if mode:
                valid_modes = ["standard", "uncensored", "coding", "creative"]
                if mode.lower() in valid_modes:
                    self.agent.set_mode(mode.lower())
                    await ctx.send(f"✅ Mode changed to: **{mode.lower()}**")
                else:
                    await ctx.send(f"❌ Invalid mode. Use: {', '.join(valid_modes)}")
            else:
                await ctx.send(f"Current mode: **{self.agent.mode}**\n\nUsage: !mode [standard|uncensored|coding|creative]")
        
        @self.bot.command(name='tools')
        async def cmd_tools(ctx):
            tools = self.agent.tools.list_tools()
            
            embed = discord.Embed(title="🛠️ Available Tools", color=0x3b82f6)
            for tool in tools:
                embed.add_field(name=tool, value=" ", inline=False)
            
            await ctx.send(embed=embed)
        
        # Start the bot
        await self.bot.start(self.token)
    
    async def handle_mention(self, message, content):
        """Handle when the bot is mentioned"""
        print(f"📱 Discord message from {message.author}: {content[:50]}...")
        
        # Show typing indicator
        async with message.channel.typing():
            try:
                # Track tools
                tools_used = []
                
                async def on_tool_start(name, args):
                    tools_used.append(name)
                    await message.channel.send(f"🔧 Using: {name}")
                
                # Get response
                response = await self.agent.chat(
                    content,
                    on_tool_start=on_tool_start
                )
                
                # Send response (split if too long for Discord)
                if len(response) > 2000:
                    for i in range(0, len(response), 2000):
                        await message.channel.send(response[i:i+2000])
                else:
                    await message.channel.send(response)
                
                # Show tools used
                if tools_used:
                    tools_text = "Tools: " + ", ".join(tools_used)
                    await message.channel.send(tools_text)
                
            except Exception as e:
                print(f"❌ Error: {e}")
                await message.channel.send(f"❌ Error: {str(e)}")


async def run_discord_bot():
    """Run the Discord bot"""
    token = os.getenv("DISCORD_BOT_TOKEN")
    
    if not token:
        print("""
╔═══════════════════════════════════════════════════════════╗
║              DISCORD BOT SETUP                             ║
╚═══════════════════════════════════════════════════════════╝

❌ DISCORD_BOT_TOKEN not set!

To set up Discord bot:

1. Go to https://discord.com/developers
2. Click "New Application"
3. Name it "AI Agent" and create
4. Go to "Bot" section
5. Click "Add Bot"
6. Copy the bot token
7. Add to .env file:
   notepad C:\\Users\\Aayu\\ultimate-agent\\.env
   
8. Add this line:
   DISCORD_BOT_TOKEN=your_token_here

9. Run again:
   python main.py --discord
        """)
        return
    
    # Create agent
    agent = Agent(mode="standard")
    
    # Create and start bot
    bot = DiscordBot(agent, token)
    await bot.start()


if __name__ == "__main__":
    asyncio.run(run_discord_bot())
