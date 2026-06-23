"""
FastAPI server for the agent system
"""
import json
import asyncio
import uuid
from typing import Dict, Optional
from pathlib import Path

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, StreamingResponse
from pydantic import BaseModel

from ..core.agent import Agent
from ..core.orchestrator import AgentConfig


# Request/Response models
class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = None
    provider: str = "ollama"
    model: Optional[str] = None
    uncensored: bool = False


class ChatResponse(BaseModel):
    response: str
    session_id: str
    tools_used: list
    files_changed: list


class SessionInfo(BaseModel):
    session_id: str
    provider: str
    model: str
    message_count: int


# Session storage
sessions: Dict[str, Agent] = {}


def create_app() -> FastAPI:
    """Create and configure the FastAPI application"""
    
    app = FastAPI(
        title="AI Agent System",
        description="A powerful AI agent with tool use capabilities",
        version="1.0.0"
    )
    
    # Mount static files for UI
    ui_dir = Path(__file__).parent.parent / "ui"
    if ui_dir.exists():
        app.mount("/static", StaticFiles(directory=str(ui_dir)), name="static")
    
    @app.get("/", response_class=HTMLResponse)
    async def root():
        """Serve the main UI"""
        ui_file = ui_dir / "index.html"
        if ui_file.exists():
            return ui_file.read_text()
        return """
        <html>
            <head><title>AI Agent System</title></head>
            <body>
                <h1>AI Agent System</h1>
                <p>API is running. Use /docs for API documentation.</p>
                <p>WebSocket endpoint: ws://localhost:8000/ws/{session_id}</p>
            </body>
        </html>
        """
    
    @app.post("/api/chat", response_model=ChatResponse)
    async def chat(request: ChatRequest):
        """Send a message to the agent (non-streaming)"""
        session_id = request.session_id or str(uuid.uuid4())
        
        # Get or create agent
        agent = get_or_create_agent(
            session_id,
            provider=request.provider,
            model=request.model
        )
        
        # Track tool usage
        tools_used = []
        async def on_tool_start(name, args):
            tools_used.append(name)
        
        # Process message
        response = await agent.chat(
            request.message,
            on_tool_start=on_tool_start
        )
        
        return ChatResponse(
            response=response,
            session_id=session_id,
            tools_used=tools_used,
            files_changed=[]
        )
    
    @app.post("/api/chat/stream")
    async def chat_stream(request: ChatRequest):
        """Send a message with streaming response"""
        session_id = request.session_id or str(uuid.uuid4())
        
        agent = get_or_create_agent(
            session_id,
            provider=request.provider,
            model=request.model
        )
        
        async def generate():
            async for token in agent.chat_stream(request.message):
                yield f"data: {json.dumps({'token': token})}\n\n"
            yield f"data: {json.dumps({'done': True, 'session_id': session_id})}\n\n"
        
        return StreamingResponse(
            generate(),
            media_type="text/event-stream"
        )
    
    @app.websocket("/ws/{session_id}")
    async def websocket_chat(websocket: WebSocket, session_id: str):
        """WebSocket endpoint for real-time chat"""
        await websocket.accept()
        
        # Get provider/model from query params
        params = websocket.query_params
        provider = params.get("provider", "ollama")
        model = params.get("model")
        uncensored = params.get("uncensored", "false").lower() == "true"
        
        agent = get_or_create_agent(
            session_id, 
            provider=provider, 
            model=model,
            uncensored=uncensored
        )
        
        try:
            while True:
                # Receive message
                data = await websocket.receive_json()
                message = data.get("message", "")
                
                if not message:
                    continue
                
                # Track tools
                tools_used = []
                
                async def on_tool_start(name, args):
                    tools_used.append(name)
                    await websocket.send_json({
                        "type": "tool_start",
                        "tool": name,
                        "args": args
                    })
                
                async def on_tool_end(name, result, success):
                    await websocket.send_json({
                        "type": "tool_end",
                        "tool": name,
                        "result": result[:500] if result else "",  # Truncate for UI
                        "success": success
                    })
                
                # Process with streaming
                async for token in agent.chat_stream(
                    message,
                    on_tool_start=on_tool_start,
                    on_tool_end=on_tool_end
                ):
                    await websocket.send_json({
                        "type": "token",
                        "content": token
                    })
                
                # Send completion
                await websocket.send_json({
                    "type": "done",
                    "tools_used": tools_used,
                    "session_id": session_id
                })
                
        except WebSocketDisconnect:
            # Clean up if needed
            pass
    
    @app.get("/api/sessions")
    async def list_sessions():
        """List all active sessions"""
        return [
            SessionInfo(
                session_id=sid,
                provider="ollama",  # TODO: Track this
                model="llama3.1",
                message_count=len(agent.orchestrator.context.messages)
            )
            for sid, agent in sessions.items()
        ]
    
    @app.get("/api/sessions/{session_id}")
    async def get_session(session_id: str):
        """Get session details"""
        if session_id not in sessions:
            raise HTTPException(status_code=404, detail="Session not found")
        
        agent = sessions[session_id]
        return agent.get_history()
    
    @app.delete("/api/sessions/{session_id}")
    async def delete_session(session_id: str):
        """Delete a session"""
        if session_id in sessions:
            del sessions[session_id]
        return {"status": "deleted"}
    
    @app.post("/api/sessions/{session_id}/clear")
    async def clear_session(session_id: str):
        """Clear session history"""
        if session_id not in sessions:
            raise HTTPException(status_code=404, detail="Session not found")
        
        sessions[session_id].clear_history()
        return {"status": "cleared"}
    
    @app.get("/api/workspace/{session_id}/files")
    async def list_workspace_files(session_id: str, path: str = "."):
        """List files in workspace"""
        if session_id not in sessions:
            raise HTTPException(status_code=404, detail="Session not found")
        
        agent = sessions[session_id]
        result = await agent.tools.execute("list_files", path=path)
        
        return {
            "output": result.output,
            "success": result.success
        }
    
    @app.get("/api/workspace/{session_id}/file")
    async def read_workspace_file(session_id: str, path: str):
        """Read a file from workspace"""
        if session_id not in sessions:
            raise HTTPException(status_code=404, detail="Session not found")
        
        agent = sessions[session_id]
        result = await agent.tools.execute("read_file", path=path)
        
        return {
            "content": result.output,
            "success": result.success
        }
    
    @app.get("/health")
    async def health():
        """Health check endpoint"""
        return {"status": "healthy", "sessions": len(sessions)}
    
    def get_or_create_agent(
        session_id: str,
        provider: str = "ollama",
        model: str = None,
        uncensored: bool = False
    ) -> Agent:
        """Get existing agent or create new one"""
        if session_id not in sessions:
            workspace = str(Path.home() / "agent-workspace" / session_id)
            
            if uncensored:
                sessions[session_id] = Agent.create_uncensored(
                    model=model,
                    workspace_dir=workspace
                )
            else:
                sessions[session_id] = Agent.create(
                    provider=provider,
                    model=model or "llama3.1",
                    workspace_dir=workspace
                )
        return sessions[session_id]
    
    return app
