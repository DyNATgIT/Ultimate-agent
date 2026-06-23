"""
FastAPI Server for Ultimate AI Agent
"""
import sys
import json
import uuid
from typing import Dict, Optional
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from core.agent import Agent
from core.config import Config


class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = None
    mode: str = "standard"


sessions: Dict[str, Agent] = {}


def create_app() -> FastAPI:
    """Create the FastAPI application"""
    
    app = FastAPI(title="Ultimate AI Agent", version="2.0.0")
    
    Config.setup_directories()
    
    ui_dir = Path(__file__).parent.parent / "ui"
    if ui_dir.exists():
        app.mount("/static", StaticFiles(directory=str(ui_dir)), name="static")
    
    @app.get("/", response_class=HTMLResponse)
    async def root():
        ui_file = ui_dir / "index.html"
        if ui_file.exists():
            return ui_file.read_text(encoding='utf-8')
        return "<h1>Ultimate AI Agent</h1>"
    
    @app.websocket("/ws/{session_id}")
    async def websocket_chat(websocket: WebSocket, session_id: str):
        await websocket.accept()
        
        mode = websocket.query_params.get("mode", "standard")
        agent = get_or_create_agent(session_id, mode)
        
        try:
            while True:
                data = await websocket.receive_json()
                message = data.get("message", "")
                
                if not message:
                    continue
                
                tools_used = []
                
                async def on_tool_start(name, args):
                    tools_used.append(name)
                    try:
                        await websocket.send_json({
                            "type": "tool_start",
                            "tool": name,
                            "args": str(args)[:100]
                        })
                    except:
                        pass
                
                async def on_tool_end(name, result, success):
                    try:
                        await websocket.send_json({
                            "type": "tool_end",
                            "tool": name,
                            "success": success,
                            "result": str(result)[:200]
                        })
                    except:
                        pass
                
                try:
                    async for chunk in agent.chat_stream(
                        message,
                        on_tool_start=on_tool_start,
                        on_tool_end=on_tool_end
                    ):
                        await websocket.send_json({
                            "type": "token",
                            "content": chunk
                        })
                    
                    await websocket.send_json({
                        "type": "done",
                        "tools_used": tools_used
                    })
                except Exception as e:
                    await websocket.send_json({
                        "type": "error",
                        "message": str(e)
                    })
                
        except WebSocketDisconnect:
            pass
        except Exception as e:
            print(f"WebSocket error: {e}")
    
    @app.get("/api/models")
    async def list_models():
        try:
            import httpx
            import asyncio
            async with httpx.AsyncClient() as client:
                response = await client.get(f"{Config.OLLAMA_HOST}/api/tags")
                data = response.json()
                models = [m["name"] for m in data.get("models", [])]
                return {"models": models}
        except:
            return {"models": [Config.OLLAMA_MODEL]}
    
    @app.post("/api/models/{model_name}")
    async def switch_model(model_name: str):
        for session_id, agent in sessions.items():
            agent.llm.providers["ollama"].model = model_name
        Config.OLLAMA_MODEL = model_name
        return {"status": "switched", "model": model_name}
    
    @app.get("/api/tools")
    async def list_tools():
        agent = get_or_create_agent("temp")
        return {"tools": agent.tools.list_tools()}
    
    @app.get("/health")
    async def health():
        return {"status": "healthy", "sessions": len(sessions), "model": Config.OLLAMA_MODEL}
    
    def get_or_create_agent(session_id: str, mode: str = "standard") -> Agent:
        if session_id not in sessions:
            workspace = str(Config.WORKSPACE_DIR / session_id)
            sessions[session_id] = Agent(workspace_dir=workspace, mode=mode)
        return sessions[session_id]
    
    return app
