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
    
    @app.get("/dashboard", response_class=HTMLResponse)
    async def dashboard():
        dashboard_file = ui_dir / "dashboard.html"
        if dashboard_file.exists():
            return dashboard_file.read_text(encoding='utf-8')
        return "<h1>Dashboard</h1>"
    
    @app.get("/voice.js")
    async def voice_js():
        from fastapi.responses import FileResponse
        voice_file = ui_dir / "voice.js"
        if voice_file.exists():
            return FileResponse(str(voice_file), media_type="application/javascript")
        return ""
    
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
                    # Track tools and images
                    tool_results = []
                    
                    async def on_tool_start(name, args):
                        await websocket.send_json({
                            "type": "tool_start",
                            "tool": name
                        })
                    
                    async def on_tool_end(name, result, success):
                        tool_results.append({"name": name, "result": result, "success": success})
                        await websocket.send_json({
                            "type": "tool_end",
                            "tool": name,
                            "success": success,
                            "result": result[:500] if result else ""
                        })
                    
                    async def on_thinking(thought):
                        await websocket.send_json({
                            "type": "thinking",
                            "content": thought
                        })
                    
                    # Process message with thinking
                    full_response = ""
                    async for chunk in agent.chat_stream(
                        message,
                        on_tool_start=on_tool_start,
                        on_tool_end=on_tool_end,
                        on_thinking=on_thinking
                    ):
                        full_response += chunk
                        await websocket.send_json({
                            "type": "token",
                            "content": chunk
                        })
                    
                    # Check for images in tool results
                    image_url = None
                    for tr in tool_results:
                        if tr["result"] and "[IMAGE:" in tr["result"]:
                            import re
                            match = re.search(r'\[IMAGE:(.+?)\]', tr["result"])
                            if match:
                                filename = match.group(1)
                                image_url = f"/api/workspace/{session_id}/files/{filename}"
                                break
                    
                    # Send image if found
                    if image_url:
                        await websocket.send_json({
                            "type": "image",
                            "url": image_url
                        })
                    
                    # Send completion
                    await websocket.send_json({
                        "type": "done",
                        "tools_used": [tr["name"] for tr in tool_results]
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
        """Switch to a different model or provider"""
        
        # Cloud providers
        cloud_providers = {
            "nvidia": "nvidia",
            "cerebras": "cerebras",
            "freellmapi": "freellmapi",
            "openrouter": "openrouter",
            "groq": "groq",
            "together": "together"
        }
        
        for session_id, agent in sessions.items():
            if model_name in cloud_providers:
                # Switch to cloud provider
                agent.orchestrator.preferred_provider = cloud_providers[model_name]
                print(f"Switched to cloud provider: {model_name}")
            else:
                # Switch Ollama model
                agent.llm.providers["ollama"].model = model_name
                agent.orchestrator.preferred_provider = "ollama"
                Config.OLLAMA_MODEL = model_name
                print(f"Switched to Ollama model: {model_name}")
        
        return {"status": "switched", "model": model_name, "provider": cloud_providers.get(model_name, "ollama")}
    
    @app.get("/api/tools")
    async def list_tools():
        agent = get_or_create_agent("temp")
        return {"tools": agent.tools.list_tools()}
    
    @app.get("/api/workspace/{session_id}/files/{filename}")
    async def get_workspace_file(session_id: str, filename: str):
        """Get a file from workspace (for images)"""
        from fastapi.responses import FileResponse
        
        if session_id not in sessions:
            raise HTTPException(404, "Session not found")
        
        agent = sessions[session_id]
        file_path = Path(agent.workspace_dir) / filename
        
        if not file_path.exists():
            raise HTTPException(404, "File not found")
        
        return FileResponse(str(file_path))
    
    @app.get("/api/workspace/temp/files/{filename}")
    async def get_temp_workspace_file(filename: str):
        """Get a file from workspace"""
        from fastapi.responses import FileResponse
        
        # Search for the file in all session workspaces
        for session_dir in Config.WORKSPACE_DIR.iterdir():
            if session_dir.is_dir():
                file_path = session_dir / filename
                if file_path.exists():
                    return FileResponse(str(file_path))
        
        # Also check in workspace root
        file_path = Config.WORKSPACE_DIR / filename
        if file_path.exists():
            return FileResponse(str(file_path))
        
        raise HTTPException(404, "File not found")
    
    @app.get("/api/workspace/{session_id}/files/{filename}")
    async def get_session_file(session_id: str, filename: str):
        """Get a file from a specific session workspace"""
        from fastapi.responses import FileResponse
        
        file_path = Config.WORKSPACE_DIR / session_id / filename
        if file_path.exists():
            return FileResponse(str(file_path))
        
        raise HTTPException(404, "File not found")
    
    @app.get("/health")
    async def health():
        return {"status": "healthy", "sessions": len(sessions), "model": Config.OLLAMA_MODEL}
    
    @app.get("/api/scheduler/tasks")
    async def list_scheduled_tasks():
        """List all scheduled tasks"""
        agent = get_or_create_agent("temp")
        return {"tasks": agent.list_scheduled_tasks()}
    
    @app.post("/api/scheduler/tasks")
    async def add_scheduled_task(request: dict):
        """Add a scheduled task"""
        agent = get_or_create_agent("temp")
        task = agent.add_scheduled_task(
            name=request.get("name", "Unnamed"),
            prompt=request.get("prompt", ""),
            schedule=request.get("schedule", "daily:09:00"),
            description=request.get("description", "")
        )
        return {"task": {"id": task.id, "name": task.name, "schedule": task.schedule}}
    
    @app.delete("/api/scheduler/tasks/{task_id}")
    async def remove_scheduled_task(task_id: str):
        """Remove a scheduled task"""
        agent = get_or_create_agent("temp")
        agent.remove_scheduled_task(task_id)
        return {"status": "removed"}
    
    @app.get("/api/scheduler/stats")
    async def scheduler_stats():
        """Get scheduler statistics"""
        agent = get_or_create_agent("temp")
        return agent.get_scheduler_stats()
    
    @app.get("/api/voice/status")
    async def voice_status():
        """Get voice system status"""
        try:
            from integrations.voice import VoiceManager
            voice = VoiceManager()
            return voice.get_status()
        except:
            return {"tts_available": False, "stt_available": False}
    
    @app.post("/api/voice/speak")
    async def voice_speak(request: dict):
        """Convert text to speech"""
        text = request.get("text", "")
        if not text:
            return {"error": "No text provided"}
        
        try:
            from integrations.voice import VoiceManager
            voice = VoiceManager()
            audio = await voice.text_to_speech(text)
            if audio:
                return {"audio": audio.hex(), "format": "wav"}
            return {"error": "TTS not available"}
        except Exception as e:
            return {"error": str(e)}
    
    def get_or_create_agent(session_id: str, mode: str = "standard") -> Agent:
        if session_id not in sessions:
            workspace = str(Config.WORKSPACE_DIR / session_id)
            sessions[session_id] = Agent(workspace_dir=workspace, mode=mode)
        return sessions[session_id]
    
    return app
