# Diff Viewer Feature

The `view_diff` tool renders beautiful GitHub-style diffs in your browser.

## How It Works

1. **You ask Cursor** about a PR or commit diff
2. **Cursor calls** the `view_diff` MCP tool
3. **Server fetches** the diff from GitHub/Codeberg
4. **Generates HTML** with GitHub-style CSS
5. **Opens browser** with the rendered diff

## Supported URLs

### Pull Requests
```
https://github.com/owner/repo/pull/123
https://codeberg.org/owner/repo/pulls/456
```

### Commits
```
https://github.com/owner/repo/commit/abc123def456
https://codeberg.org/owner/repo/commit/def456abc123
```

## Example Usage in Cursor

```
Show me the diff for https://github.com/torvalds/linux/pull/123
```

```
View changes in https://codeberg.org/forgejo/forgejo/commit/abc123
```

```
Open the diff viewer for this PR: https://github.com/owner/repo/pull/456
```

## Features

### GitHub-Style Dark Theme
- Matches GitHub's modern dark theme
- Easy on the eyes for code review
- Professional appearance

### Color-Coded Changes
- 🟢 **Green background** - Added lines
- 🔴 **Red background** - Deleted lines  
- ⚪ **White text** - Context lines

### File Organization
- Each file in its own section
- File path shown at the top
- Hunk headers show line numbers
- Easy to navigate multiple files

### Line-by-Line View
- Every change is clearly visible
- Context lines included
- Proper indentation preserved
- Monospace font for code clarity

## What You See

### Header Section
```
Diff Viewer
N file(s) changed
View on platform →
```

### File Sections
Each file shows:
- **File path** (e.g., `src/main.py`)
- **Hunk headers** (e.g., `@@ -10,5 +10,7 @@`)
- **Line changes**:
  - `+ new line` in green
  - `- deleted line` in red
  - ` unchanged line` in white

## Technical Details

- **HTML Generation**: Pure Python, no external diff libraries
- **Syntax**: Standard unified diff format
- **Storage**: Temporary HTML files (cleaned up by OS)
- **Browser**: Uses Python's `webbrowser` module (opens default browser)
- **Styling**: Inline CSS, no external dependencies

## Testing

Run the test script to see a sample diff:

```bash
python test_diff_viewer.py
```

This opens a sample diff showing:
- File additions/deletions
- Multiple files
- Proper formatting

## Tips

1. **Large Diffs**: Works with diffs of any size
2. **Multiple Files**: Handles PRs with many changed files
3. **Binary Files**: Shows diff metadata for binary files
4. **Refresh**: Simply ask Cursor again to regenerate
5. **Save**: The HTML file stays in `/tmp/` until reboot

## Implementation

The diff viewer is built into the same MCP server as the review tools:
- No extra configuration needed
- Same authentication (uses your tokens)
- Works with both platforms automatically

## Privacy

- Diffs are fetched using your personal tokens
- HTML files are stored locally only
- No external services or tracking
- Files auto-cleaned by your OS

---

**Ready to use!** Just restart Cursor and ask to view any PR or commit diff.
