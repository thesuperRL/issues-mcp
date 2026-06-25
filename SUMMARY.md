# Project Summary

## What Was Built

A clean, simple MCP (Model Context Protocol) server in Python that integrates with Cursor to check PR reviews, change requests, and conversations on both **GitHub** and **Codeberg**.

## File Structure

```
pr-reviews-mcp/
├── pr_reviews_mcp/          # Main package
│   ├── __init__.py          # Package init
│   └── server.py            # MCP server implementation (~330 lines)
├── pyproject.toml           # Python dependencies and build config
├── .env.example             # Environment variable template
├── .gitignore               # Git ignore patterns
├── README.md                # Full documentation
├── EXAMPLES.md              # Usage examples
├── cursor-mcp-config.json   # Example Cursor config
├── install.sh               # Quick install script
└── test_platforms.py        # Platform detection tests
```

## Core Features

### Four MCP Tools

1. **`check_pr_reviews`** - Complete PR analysis
   - All reviews (approved/changes requested/commented)
   - Change requests with reviewer feedback
   - Code-level review comments with file paths
   - General PR discussion threads
   - Formatted markdown output

2. **`get_pr_status`** - Quick status summary
   - Approval count
   - Change request count
   - Comment counts
   - List of reviewers requesting changes

3. **`view_diff`** - Remote diff viewer
   - Renders PR or commit diffs in GitHub-style HTML
   - Opens automatically in browser
   - Syntax highlighting and color-coded changes
   - Dark theme matching GitHub's design
   - Works with both PRs and individual commits

4. **`view_local_diff`** - Local git diff viewer
   - View uncommitted changes before committing
   - Review staged changes before pushing
   - Compare local branch to remote branches
   - Same GitHub-style UI as remote diffs
   - No network request needed

### Platform Support

| Platform | Status | Library | API |
|----------|--------|---------|-----|
| GitHub | ✅ Full | PyGithub | GitHub REST API |
| Codeberg | ✅ Full | httpx (direct) | Gitea REST API |

Both platforms provide identical functionality through a unified interface.

## Design Decisions

### Why Python?
- Cleaner syntax for API calls vs TypeScript
- Excellent libraries (PyGithub, httpx)
- Easier to maintain (~330 lines total)
- Native async support

### Why Separate Fetch Functions?
- GitHub uses PyGithub (feature-rich, well-maintained)
- Codeberg uses direct API calls (Gitea API is simple)
- Platform-specific logic isolated
- Easy to add more platforms later

### Why Four Tools?
- `check_pr_reviews`: Detailed analysis for investigation
- `get_pr_status`: Quick status for triage
- `view_diff`: Visual remote code review in browser
- `view_local_diff`: Visual local changes review
- Lets Cursor choose the right tool for the query

## Integration with Cursor

Add to `~/.cursor/mcp.json`:

```json
{
  "mcpServers": {
    "pr-reviews": {
      "command": "python3",
      "args": ["-m", "pr_reviews_mcp.server"],
      "env": {
        "GITHUB_TOKEN": "ghp_...",
        "CODEBERG_TOKEN": "token_..."
      }
    }
  }
}
```

Then ask Cursor naturally:
- "Check this PR for change requests"
- "What's the review status?"
- "Show me the diff for this PR"
- "View changes in commit abc123"
- "Show me my uncommitted changes"
- "Compare my branch to origin/main"

## Code Quality

- ✅ Syntax validated with `py_compile`
- ✅ Type hints throughout
- ✅ Clear function separation
- ✅ Comprehensive error handling
- ✅ No external config files needed
- ✅ Minimal dependencies (4 total)

## Dependencies

```toml
mcp>=1.0.0           # Model Context Protocol SDK
pygithub>=2.1.1      # GitHub API wrapper
httpx>=0.27.0        # Async HTTP for Codeberg
requests>=2.31.0     # HTTP for GitHub diffs
python-dotenv>=1.0.0 # Environment variable loading
```

## Quick Start

```bash
# 1. Install
pip install -e .

# 2. Configure tokens
cp .env.example .env
# Edit .env with your tokens

# 3. Add to Cursor config
# See cursor-mcp-config.json

# 4. Restart Cursor

# 5. Use naturally!
"Check https://github.com/owner/repo/pull/123"
```

## What Makes This Clean

1. **Single responsibility** - Each function does one thing
2. **Platform abstraction** - Unified interface for both platforms
3. **No over-engineering** - No abstractions for single-use code
4. **Clear naming** - Function names describe exactly what they do
5. **Minimal state** - Tokens loaded once, no global state
6. **Direct approach** - No middleware, no complex patterns

## Future Enhancements (if needed)

- Filter by resolved/unresolved status
- Date range filtering
- Specific reviewer filtering
- GitLab support (similar to Codeberg)
- Support for review threads/conversations
- Webhook notifications

But remember: **only add features when actually needed**. This implementation solves the stated problem completely.
