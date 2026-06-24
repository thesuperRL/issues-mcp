#!/bin/bash
# Test if the MCP server is working

echo "Testing PR Reviews MCP Server..."
echo ""

# Activate venv and test the server can start
source .venv/bin/activate

# Check if the module can be imported
echo "✓ Checking if module is installed..."
python -c "import pr_reviews_mcp.server" 2>/dev/null
if [ $? -eq 0 ]; then
    echo "  ✅ Module found"
else
    echo "  ❌ Module not found"
    exit 1
fi

# Check tokens
echo ""
echo "✓ Checking tokens..."
if [ -f .env ]; then
    source .env
    if [ "$GITHUB_TOKEN" != "your_github_token_here" ] && [ ! -z "$GITHUB_TOKEN" ]; then
        echo "  ✅ GitHub token configured"
    else
        echo "  ⚠️  GitHub token not configured"
    fi
    
    if [ ! -z "$CODEBERG_TOKEN" ] && [ "$CODEBERG_TOKEN" != "your_codeberg_token_here" ]; then
        echo "  ✅ Codeberg token configured"
    else
        echo "  ⚠️  Codeberg token not configured"
    fi
else
    echo "  ❌ .env file not found"
fi

echo ""
echo "✓ MCP configuration location:"
echo "  ~/.cursor/mcp.json"
if [ -f ~/.cursor/mcp.json ]; then
    echo "  ✅ Configuration file exists"
else
    echo "  ⚠️  Configuration file not found"
fi

echo ""
echo "Server is ready to use!"
echo ""
echo "To use in Cursor:"
echo "1. Restart Cursor"
echo "2. Ask: 'Check https://codeberg.org/owner/repo/pulls/123 for reviews'"
