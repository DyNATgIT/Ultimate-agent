"""
Main entry point for the AI Agent System
"""
import argparse
import uvicorn
from api.server import create_app


def main():
    parser = argparse.ArgumentParser(description="AI Agent System")
    parser.add_argument("--host", default="0.0.0.0", help="Host to bind to")
    parser.add_argument("--port", type=int, default=8000, help="Port to bind to")
    parser.add_argument("--reload", action="store_true", help="Enable auto-reload")
    
    args = parser.parse_args()
    
    print(f"""
╔═══════════════════════════════════════════════════════════╗
║                   AI Agent System                         ║
╠═══════════════════════════════════════════════════════════╣
║  Server:  http://{args.host}:{args.port}                    
║  API:     http://{args.host}:{args.port}/docs               
║  Health:  http://{args.host}:{args.port}/health             
╚═══════════════════════════════════════════════════════════╝

Starting server...
    """)
    
    app = create_app()
    uvicorn.run(
        app,
        host=args.host,
        port=args.port,
        reload=args.reload
    )


if __name__ == "__main__":
    main()
