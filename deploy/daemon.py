"""
Daemon Mode - Run agent as background service (Inspired by OpenJarvis)

Features:
- Run as background process
- Auto-restart on crash
- Log to file
- System tray icon (optional)
"""
import os
import sys
import signal
import logging
import asyncio
from pathlib import Path
from datetime import datetime

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('agent.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger('agent-daemon')


class AgentDaemon:
    """
    Daemon for running the agent as a background service
    
    Usage:
        # Start daemon
        python deploy/daemon.py start
        
        # Stop daemon
        python deploy/daemon.py stop
        
        # Check status
        python deploy/daemon.py status
    """
    
    def __init__(self, pid_file: str = "agent.pid"):
        self.pid_file = pid_file
        self.running = False
    
    def start(self):
        """Start the agent daemon"""
        logger.info("Starting Ultimate AI Agent daemon...")
        
        # Write PID file
        with open(self.pid_file, 'w') as f:
            f.write(str(os.getpid()))
        
        # Setup signal handlers
        signal.signal(signal.SIGTERM, self._handle_shutdown)
        signal.signal(signal.SIGINT, self._handle_shutdown)
        
        self.running = True
        
        # Start the agent
        self._run_agent()
    
    def stop(self):
        """Stop the agent daemon"""
        if os.path.exists(self.pid_file):
            with open(self.pid_file, 'r') as f:
                pid = int(f.read().strip())
            
            try:
                os.kill(pid, signal.SIGTERM)
                logger.info(f"Stopped agent daemon (PID: {pid})")
            except ProcessLookupError:
                logger.warning("Agent daemon not running")
            
            os.remove(self.pid_file)
        else:
            logger.warning("PID file not found")
    
    def status(self):
        """Check daemon status"""
        if os.path.exists(self.pid_file):
            with open(self.pid_file, 'r') as f:
                pid = int(f.read().strip())
            
            try:
                os.kill(pid, 0)  # Check if process exists
                return {"status": "running", "pid": pid}
            except ProcessLookupError:
                return {"status": "not running", "pid": None}
        
        return {"status": "not running", "pid": None}
    
    def _run_agent(self):
        """Run the agent"""
        import uvicorn
        from api.server import create_app
        
        app = create_app()
        
        logger.info("Agent started on http://0.0.0.0:8000")
        uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")
    
    def _handle_shutdown(self, signum, frame):
        """Handle shutdown signal"""
        logger.info("Shutting down agent daemon...")
        self.running = False
        if os.path.exists(self.pid_file):
            os.remove(self.pid_file)
        sys.exit(0)


def create_systemd_service():
    """Create systemd service file for Linux"""
    service_content = """[Unit]
Description=Ultimate AI Agent
After=network.target

[Service]
Type=simple
User={user}
WorkingDirectory={workdir}
ExecStart={python} {workdir}/main.py --host 0.0.0.0 --port 8000
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
""".format(
        user=os.getenv("USER", "root"),
        workdir=os.getcwd(),
        python=sys.executable
    )
    
    service_path = Path("/etc/systemd/system/ultimate-agent.service")
    
    try:
        service_path.write_text(service_content)
        print(f"Service file created: {service_path}")
        print()
        print("To enable and start:")
        print("  sudo systemctl enable ultimate-agent")
        print("  sudo systemctl start ultimate-agent")
        print()
        print("To check status:")
        print("  sudo systemctl status ultimate-agent")
    except PermissionError:
        print("Need sudo to create systemd service")
        print(f"Service content:\n{service_content}")


def create_launchd_plist():
    """Create launchd plist for macOS"""
    plist_content = """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.ultimate-agent</string>
    <key>ProgramArguments</key>
    <array>
        <string>{python}</string>
        <string>{workdir}/main.py</string>
        <string>--host</string>
        <string>0.0.0.0</string>
        <string>--port</string>
        <string>8000</string>
    </array>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <true/>
    <key>WorkingDirectory</key>
    <string>{workdir}</string>
    <key>StandardOutPath</key>
    <string>/tmp/ultimate-agent.log</string>
    <key>StandardErrorPath</key>
    <string>/tmp/ultimate-agent-error.log</string>
</dict>
</plist>
""".format(
        workdir=os.getcwd(),
        python=sys.executable
    )
    
    plist_path = Path.home() / "Library/LaunchAgents/com.ultimate-agent.plist"
    
    try:
        plist_path.write_text(plist_content)
        print(f"LaunchAgent plist created: {plist_path}")
        print()
        print("To load and start:")
        print(f"  launchctl load {plist_path}")
        print(f"  launchctl start com.ultimate-agent")
    except Exception as e:
        print(f"Error: {e}")
        print(f"Plist content:\n{plist_content}")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Ultimate AI Agent Daemon")
    parser.add_argument("action", choices=["start", "stop", "status", "install"],
                       help="Action to perform")
    
    args = parser.parse_args()
    
    daemon = AgentDaemon()
    
    if args.action == "start":
        daemon.start()
    elif args.action == "stop":
        daemon.stop()
    elif args.action == "status":
        status = daemon.status()
        print(f"Status: {status['status']}")
        if status['pid']:
            print(f"PID: {status['pid']}")
    elif args.action == "install":
        if sys.platform == "linux":
            create_systemd_service()
        elif sys.platform == "darwin":
            create_launchd_plist()
        else:
            print("Auto-start not supported on this platform")
            print("Run manually: python main.py")
