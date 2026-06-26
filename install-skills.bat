@echo off
echo ╔═══════════════════════════════════════════════════════════╗
echo ║         Installing Skills into Ultimate Agent             ║
echo ╚═══════════════════════════════════════════════════════════╝
echo.

cd /d "%~dp0"

echo 📦 Installing Python dependencies...
pip install httpx -q

echo.
echo 📥 Installing skills...
python scripts/install_skills.py

echo.
echo ✅ Done! Restart the agent to use the skills.
echo.
echo    python main.py
echo.
pause
