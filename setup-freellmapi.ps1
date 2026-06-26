# FreeLLMAPI Setup Script for Windows
# No Docker required - uses Node.js directly

Write-Host "╔═══════════════════════════════════════════════════════════╗"
Write-Host "║         FreeLLMAPI Setup (No Docker Required)             ║"
Write-Host "╚═══════════════════════════════════════════════════════════╝"
Write-Host ""

# Check if Node.js is installed
if (-not (Get-Command node -ErrorAction SilentlyContinue)) {
    Write-Host "❌ Node.js not found. Installing..."
    winget install OpenJS.NodeJS.LTS
    Write-Host "✅ Node.js installed"
} else {
    Write-Host "✅ Node.js found: $(node --version)"
}

# Clone FreeLLMAPI
Write-Host ""
Write-Host "📥 Downloading FreeLLMAPI..."
if (Test-Path "freellmapi") {
    Write-Host "   Already downloaded"
} else {
    git clone https://github.com/tashfeenahmed/freellmapi.git
}

# Install dependencies
Write-Host ""
Write-Host "📦 Installing dependencies..."
cd freellmapi
npm install

# Create .env file
Write-Host ""
Write-Host "📝 Creating configuration..."
$encryptionKey = -join ((1..32) | ForEach-Object { '{0:x}' -f (Get-Random -Max 16) })
@"
ENCRYPTION_KEY=$encryptionKey
PORT=8080
"@ | Out-File -FilePath .env -Encoding UTF8

Write-Host ""
Write-Host "✅ FreeLLMAPI installed!"
Write-Host ""
Write-Host "To start FreeLLMAPI:"
Write-Host "  cd freellmapi"
Write-Host "  npm run dev"
Write-Host ""
Write-Host "Then open: http://localhost:8080"
Write-Host "Add your API keys in the dashboard"
Write-Host ""
Write-Host "Free providers to add:"
Write-Host "  - NVIDIA NIM (unlimited, no key)"
Write-Host "  - Groq (~1000/day)"
Write-Host "  - Cerebras (1M tokens/day)"
Write-Host "  - Together.ai (~110/day)"
Write-Host "  - OpenRouter (20+ free models)"
