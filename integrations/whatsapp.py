"""
WhatsApp Integration (Inspired by OpenJarvis)

Uses WhatsApp Web protocol via whatsapp-web.js approach
or the official WhatsApp Business API (free for small use)

Setup Options:
1. WhatsApp Web (Free, uses QR code)
2. WhatsApp Business API (Free tier available)
"""
import os
import sys
import asyncio
import json
from pathlib import Path
from typing import Optional

sys.path.insert(0, str(Path(__file__).parent.parent))

from core.agent import Agent
from core.config import Config


class WhatsAppBot:
    """
    WhatsApp bot integration
    
    Uses WhatsApp Web protocol (like OpenJarvis)
    or WhatsApp Business API
    """
    
    def __init__(self, agent: Agent, method: str = "web"):
        self.agent = agent
        self.method = method  # "web" or "api"
        self.connected = False
    
    async def start_web(self):
        """
        Start WhatsApp Web integration
        Uses a Node.js bridge (whatsapp-web.js)
        """
        print("""
╔═══════════════════════════════════════════════════════════╗
║              WHATSAPP SETUP                                ║
╠═══════════════════════════════════════════════════════════╣
║                                                            ║
║  WhatsApp integration requires a bridge.                   ║
║                                                            ║
║  Option 1: Use OpenClaw (recommended)                     ║
║    pip install openclaw                                    ║
║    openclaw channels add --channel whatsapp                ║
║                                                            ║
║  Option 2: Use n8n workflow                                ║
║    - Connect WhatsApp to n8n                               ║
║    - n8n calls our API                                     ║
║                                                            ║
║  Option 3: Use WhatsApp Business API                       ║
║    - developers.facebook.com                               ║
║    - Free for small use                                    ║
║                                                            ║
╚═══════════════════════════════════════════════════════════╝
        """)
        
        # Create webhook endpoint for WhatsApp
        return self._create_webhook()
    
    def _create_webhook(self):
        """Create webhook endpoint for receiving WhatsApp messages"""
        from fastapi import FastAPI, Request
        
        webhook_app = FastAPI()
        
        @webhook_app.post("/webhook/whatsapp")
        async def whatsapp_webhook(request: Request):
            """Receive messages from WhatsApp"""
            data = await request.json()
            
            # Extract message
            message = data.get("message", "")
            sender = data.get("from", "")
            
            if message:
                # Process with agent
                response = await self.agent.chat(message, platform="whatsapp")
                
                # Return response (your webhook handler will send it back)
                return {
                    "to": sender,
                    "message": response
                }
            
            return {"status": "ok"}
        
        @webhook_app.get("/webhook/whatsapp/verify")
        async def verify_webhook(request: Request):
            """Verify webhook for WhatsApp Business API"""
            mode = request.query_params.get("hub.mode")
            token = request.query_params.get("hub.verify_token")
            challenge = request.query_params.get("hub.challenge")
            
            # Verify token (set this in your .env)
            verify_token = os.getenv("WHATSAPP_VERIFY_TOKEN", "your-verify-token")
            
            if mode == "subscribe" and token == verify_token:
                return int(challenge)
            
            return {"error": "Verification failed"}
        
        return webhook_app
    
    async def start_api(self):
        """
        Start WhatsApp Business API integration
        """
        print("WhatsApp Business API integration")
        print("Get started at: https://developers.facebook.com")
        print()
        print("Required:")
        print("  1. Facebook Business Account")
        print("  2. WhatsApp Business API access")
        print("  3. Phone number for WhatsApp")
        print()
        print("Add to .env:")
        print("  WHATSAPP_API_TOKEN=your_token")
        print("  WHATSAPP_PHONE_ID=your_phone_id")
        
        return self._create_webhook()


class WhatsAppBusinessAPI:
    """
    WhatsApp Business API client (free tier)
    
    Free tier: 1,000 conversations/month
    """
    
    def __init__(self, token: str, phone_id: str):
        self.token = token
        self.phone_id = phone_id
        self.base_url = f"https://graph.facebook.com/v18.0/{phone_id}"
    
    async def send_message(self, to: str, message: str):
        """Send a message via WhatsApp"""
        import httpx
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/messages",
                headers={
                    "Authorization": f"Bearer {self.token}",
                    "Content-Type": "application/json"
                },
                json={
                    "messaging_product": "whatsapp",
                    "to": to,
                    "type": "text",
                    "text": {"body": message}
                }
            )
            return response.json()
