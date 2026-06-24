#!/bin/bash
# Quick install script for PR Reviews MCP server

set -e

echo "📦 Installing PR Reviews MCP Server..."
echo

# Check for Python
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 not found. Please install Python 3.10 or later."
    exit 1
fi

echo "✓ Python 3 found: $(python3 --version)"

# Install dependencies
echo
echo "Installing dependencies..."
if command -v uv &> /dev/null; then
    echo "  Using uv (faster)..."
    uv pip install -e .
else
    echo "  Using pip..."
    pip install -e .
fi

echo
echo "✅ Installation complete!"
echo
echo "Next steps:"
echo "1. Create access tokens:"
echo "   - GitHub: https://github.com/settings/tokens"
echo "   - Codeberg: https://codeberg.org/user/settings/applications"
echo
echo "2. Copy .env.example to .env and add your tokens"
echo
echo "3. Add to Cursor MCP config (~/.cursor/mcp.json):"
echo '   {
     "mcpServers": {
       "pr-reviews": {
         "command": "python3",
         "args": ["-m", "pr_reviews_mcp.server"],
         "env": {
           "GITHUB_TOKEN": "your_token",
           "CODEBERG_TOKEN": "your_token"
         }
       }
     }
   }'
echo
echo "4. Restart Cursor"
echo
echo "Test the installation:"
echo "  python3 test_platforms.py"
