# Setup Complete! ✅

Your PR Reviews MCP server is now permanently configured for Cursor.

## What Was Done

1. ✅ **Installed package** in virtual environment at `.venv/`
2. ✅ **Configured Cursor** with MCP settings at `~/.cursor/mcp.json`
3. ✅ **Codeberg token** is ready to use
4. ⚠️  **GitHub token** needs to be added (optional, only if you need GitHub)

## Current Status

```
✅ Module installed:     Yes
✅ Codeberg token:       Configured
⚠️  GitHub token:        Not configured (optional)
✅ Cursor config:        ~/.cursor/mcp.json
```

## Next Steps

### 1. Restart Cursor

Close and reopen Cursor completely for the MCP server to be recognized.

### 2. Test It Out

After restarting, try asking Cursor:

```
Check https://codeberg.org/forgejo/forgejo/pulls/1234 for reviews
```

Or:

```
What's the review status of https://codeberg.org/owner/repo/pulls/123?
```

### 3. (Optional) Add GitHub Token

If you also want to use GitHub PRs, edit `.env`:

```bash
# In /Users/ryanli/Documents/GitHub/issues-mcp/.env
GITHUB_TOKEN=ghp_your_real_token_here
```

Then update `~/.cursor/mcp.json` with your GitHub token.

## How It Works

When you ask Cursor about a PR:

1. Cursor detects you're asking about PR reviews
2. Cursor calls your MCP server automatically
3. The server uses the venv at `/Users/ryanli/Documents/GitHub/issues-mcp/.venv/`
4. It fetches data from GitHub/Codeberg using your tokens
5. Results are formatted and shown in chat

## Persistence

This setup is **permanent** because:

- ✅ MCP config is in `~/.cursor/mcp.json` (Cursor reads this on startup)
- ✅ Virtual environment is in your project directory
- ✅ Tokens are in environment variables
- ✅ Full path to Python venv is specified

The server will always be available in Cursor, even after:
- System restarts
- Cursor updates
- Opening different projects

## Troubleshooting

### If it doesn't work after restart:

1. Check MCP config exists:
   ```bash
   cat ~/.cursor/mcp.json
   ```

2. Verify the server works:
   ```bash
   cd /Users/ryanli/Documents/GitHub/issues-mcp
   ./test_mcp.sh
   ```

3. Check Cursor logs:
   - Open Cursor DevTools (Help → Toggle Developer Tools)
   - Look for MCP-related errors in console

### If tokens are rejected:

- GitHub: Verify token has `repo` or `public_repo` scope
- Codeberg: Verify token has `read:repository` scope
- Check tokens haven't expired

## Test the Setup

Run the test script anytime:

```bash
cd /Users/ryanli/Documents/GitHub/issues-mcp
./test_mcp.sh
```

## Example Queries

Once Cursor is restarted, try:

1. **Check for change requests:**
   ```
   Check this PR for change requests: https://codeberg.org/owner/repo/pulls/123
   ```

2. **Get quick status:**
   ```
   What's the review status of https://codeberg.org/owner/repo/pulls/123?
   ```

3. **View diff in browser:**
   ```
   Show me the diff for https://codeberg.org/owner/repo/pulls/123
   ```

4. **View commit changes:**
   ```
   Open the diff for https://codeberg.org/owner/repo/commit/abc123
   ```

Cursor will automatically detect the URL type and call the appropriate MCP tool!

---

**You're all set!** Restart Cursor and start asking about PRs.
