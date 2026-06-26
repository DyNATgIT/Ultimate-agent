"""
Telegram Bot Integration

Chat with your AI agent from anywhere using Telegram!

Setup:
1. Open Telegram
2. Search for @BotFather
3. Send /newbot
4. Follow instructions to create a bot
5. Copy the bot token
6. Add to .env: TELEGRAM_BOT_TOKEN=your_token
7. Run: python main.py --telegram
"""
import os
import sys
import asyncio
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from core.agent import Agent
from core.config import Config

# Import telegram modules at module level
try:
    from telegram import Update
    from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
    TELEGRAM_AVAILABLE = True
except ImportError:
    TELEGRAM_AVAILABLE = False
    print("⚠️ python-telegram-bot not installed. Run: pip install python-telegram-bot")


class TelegramBot:
    """
    Telegram bot for the Ultimate AI Agent
    """
    
    def __init__(self, agent: Agent, token: str):
        self.agent = agent
        self.token = token
        self.app = None
    
    async def start(self):
        """Start the Telegram bot"""
        if not TELEGRAM_AVAILABLE:
            print("❌ Cannot start Telegram bot - python-telegram-bot not installed")
            print("   Run: pip install python-telegram-bot")
            return
        
        # Create application
        self.app = Application.builder().token(self.token).build()
        
        # Add handlers
        self.app.add_handler(CommandHandler("start", self.cmd_start))
        self.app.add_handler(CommandHandler("help", self.cmd_help))
        self.app.add_handler(CommandHandler("clear", self.cmd_clear))
        self.app.add_handler(CommandHandler("status", self.cmd_status))
        self.app.add_handler(CommandHandler("mode", self.cmd_mode))
        self.app.add_handler(CommandHandler("tools", self.cmd_tools))
        
        # Message handler
        self.app.add_handler(MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            self.handle_message
        ))
        
        print("🤖 Telegram bot started!")
        print(f"   Agent: {self.agent.llm.get_status()['current_model']}")
        print(f"   Mode: {self.agent.mode}")
        print()
        print("   Open Telegram and search for your bot")
        print("   Send /start to begin")
        print()
        print("   Press Ctrl+C to stop")
        
        # Start polling
        await self.app.initialize()
        await self.app.start()
        await self.app.updater.start_polling()
        
        # Keep running
        try:
            while True:
                await asyncio.sleep(1)
        except KeyboardInterrupt:
            pass
        finally:
            await self.app.updater.stop()
            await self.app.stop()
            await self.app.shutdown()
    
    async def cmd_start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /start command"""
        await update.message.reply_text(
            "🤖 *Welcome to Ultimate AI Agent!*\n\n"
            "I'm your personal AI assistant with access to tools.\n\n"
            "*Commands:*\n"
            "/help - Show this message\n"
            "/clear - Clear conversation\n"
            "/status - Show agent status\n"
            "/mode [mode] - Change mode\n"
            "/tools - List available tools\n\n"
            "*Just send me a message to start!*",
            parse_mode='Markdown'
        )
    
    async def cmd_help(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /help command"""
        await update.message.reply_text(
            "🤖 *Available Commands:*\n\n"
            "/start - Welcome message\n"
            "/help - Show this help\n"
            "/clear - Clear conversation history\n"
            "/status - Show agent status\n"
            "/mode [standard|uncensored|coding|creative] - Change mode\n"
            "/tools - List available tools\n\n"
            "*What I can do:*\n"
            "• Answer questions\n"
            "• Check weather\n"
            "• Get stock prices\n"
            "• Define words\n"
            "• Tell jokes\n"
            "• And more!",
            parse_mode='Markdown'
        )
    
    async def cmd_clear(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /clear command"""
        self.agent.clear_history()
        await update.message.reply_text("✅ Conversation cleared!")
    
    async def cmd_status(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /status command"""
        status = self.agent.get_status()
        
        text = (
            f"📊 *Agent Status*\n\n"
            f"*Mode:* {status['mode']}\n"
            f"*Model:* {status['llm']['current_model']}\n"
            f"*Messages:* {status['conversation']['messages']}\n"
            f"*Tools Used:* {status['conversation']['total_tool_calls']}\n"
            f"*Skills:* {status['skills']['total_skills']}\n"
            f"*Memory:* {status['memory']['session_memories']} session"
        )
        
        await update.message.reply_text(text, parse_mode='Markdown')
    
    async def cmd_mode(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /mode command"""
        if context.args:
            mode = context.args[0].lower()
            valid_modes = ["standard", "uncensored", "coding", "creative"]
            
            if mode in valid_modes:
                self.agent.set_mode(mode)
                await update.message.reply_text(f"✅ Mode changed to: *{mode}*", parse_mode='Markdown')
            else:
                await update.message.reply_text(
                    f"❌ Invalid mode. Use: {', '.join(valid_modes)}"
                )
        else:
            await update.message.reply_text(
                f"Current mode: *{self.agent.mode}*\n\n"
                "Usage: /mode [standard|uncensored|coding|creative]",
                parse_mode='Markdown'
            )
    
    async def cmd_tools(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /tools command"""
        tools = self.agent.tools.list_tools()
        
        text = "🛠️ *Available Tools:*\n\n"
        for tool in tools:
            text += f"• {tool}\n"
        
        await update.message.reply_text(text, parse_mode='Markdown')
    
    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle regular text messages"""
        message = update.message.text
        user = update.message.from_user
        
        print(f"📱 Message from {user.first_name}: {message[:50]}...")
        
        # Show typing indicator
        await update.message.chat.send_action("typing")
        
        try:
            # Track tools
            tools_used = []
            
            async def on_tool_start(name, args):
                tools_used.append(name)
                await update.message.reply_text(f"🔧 Using: {name}")
            
            # Get response
            response = await self.agent.chat(
                message,
                on_tool_start=on_tool_start
            )
            
            # Send response (split if too long for Telegram)
            if len(response) > 4000:
                for i in range(0, len(response), 4000):
                    await update.message.reply_text(response[i:i+4000])
            else:
                await update.message.reply_text(response)
            
            # Show tools used
            if tools_used:
                tools_text = "Tools: " + ", ".join(tools_used)
                await update.message.reply_text(tools_text)
            
        except Exception as e:
            print(f"❌ Error: {e}")
            await update.message.reply_text(f"❌ Error: {str(e)}")


async def run_telegram_bot():
    """Run the Telegram bot"""
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    
    if not token:
        print("❌ TELEGRAM_BOT_TOKEN not set!")
        print()
        print("To set up Telegram bot:")
        print("1. Open Telegram")
        print("2. Search for @BotFather")
        print("3. Send /newbot")
        print("4. Follow instructions")
        print("5. Copy the bot token")
        print("6. Add to .env file:")
        print("   TELEGRAM_BOT_TOKEN=your_token")
        return
    
    # Create agent
    agent = Agent(mode="standard")
    
    # Create and start bot
    bot = TelegramBot(agent, token)
    await bot.start()


if __name__ == "__main__":
    asyncio.run(run_telegram_bot())
