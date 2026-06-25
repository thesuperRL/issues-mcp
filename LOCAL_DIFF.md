# Local Git Diff Viewer

The `view_local_diff` tool lets you view your local git changes in a beautiful GitHub-style HTML viewer, right in your browser.

## What It Does

View three types of local diffs:
1. **Uncommitted changes** - Working directory changes (not yet staged)
2. **Staged changes** - Changes ready to commit (`git add` but not `git commit`)
3. **Branch comparison** - Compare your current branch to a remote branch

## Usage in Cursor

### View Uncommitted Changes

```
Show me my uncommitted changes
```

```
View uncommitted changes in /path/to/repo
```

**Shows:** All modifications in your working directory that haven't been staged yet.

### View Staged Changes

```
View my staged changes
```

```
Show me what's staged for commit
```

**Shows:** All changes you've added with `git add` that are ready to commit.

### Compare to Remote Branch

```
Compare my branch to origin/main
```

```
Show diff between my branch and origin/develop
```

**Shows:** All commits and changes on your branch that aren't on the remote branch.

## Features

### Same Beautiful UI as Remote Diffs
- GitHub dark theme
- Color-coded additions (green) and deletions (red)
- File-by-file organization
- Hunk headers with line numbers
- Monospace font for code clarity

### No Network Required
- Works offline
- Instant results
- Uses local git commands
- No API tokens needed for local repos

### Smart Defaults
- Automatically finds git repository root
- Detects default remote branch (origin/main or origin/master)
- Shows current branch name
- Handles nested directories

## How It Works

1. **Find Git Root**: Searches up from provided path to find `.git/` directory
2. **Run Git Command**: Executes appropriate `git diff` command
3. **Generate HTML**: Creates GitHub-style HTML with the diff
4. **Open Browser**: Automatically launches in your default browser

## Git Commands Used

| Diff Type | Git Command |
|-----------|-------------|
| uncommitted | `git diff` |
| staged | `git diff --cached` |
| branch | `git diff origin/main` (or specified branch) |

## Repository Info

The tool also provides useful context:
- Current branch name
- Remote URL (if configured)
- Whether there are uncommitted changes
- Whether there are staged changes

## Examples

### Review Before Committing

You're working on a feature and want to review all your changes before committing:

```
Show me my uncommitted changes
```

Opens a diff viewer showing exactly what will be in your next commit.

### Review Staged Changes

You've staged some files and want to double-check before committing:

```
View my staged changes
```

Shows only the changes that are staged (green in `git status`).

### Compare Before Pushing

You want to see all the commits you're about to push:

```
Compare my feature-branch to origin/main
```

Shows all the differences between your branch and the remote main branch.

## Error Handling

### Not a Git Repository
```
Error: Not a git repository: /path/to/directory
```

**Solution:** Make sure you're providing a path inside a git repository.

### No Changes
```
✅ No uncommitted changes in the working directory
```

**This is good!** Your working directory is clean.

### Git Command Failed
```
Git error: [error message]
```

**Solution:** Check that git is installed and the repository is valid.

## Tips

1. **Any Directory Works**: You don't need to be at the repository root. The tool will find it automatically.

2. **Review Before Committing**: Always review your uncommitted changes before staging or committing.

3. **Check Staged Changes**: Double-check what you're about to commit with `staged` diff type.

4. **Branch Comparison**: See all your work before creating a PR by comparing to the remote branch.

5. **Visual Review**: The HTML viewer makes it much easier to spot mistakes than terminal output.

6. **No API Limits**: Unlike remote diff viewing, local diffs don't count against GitHub API rate limits.

## Workflow Integration

### Pre-Commit Review
```bash
# Make changes
vim src/main.py

# Review changes in browser
"Show me my uncommitted changes"

# Stage if looks good
git add src/main.py

# Review staged changes
"View my staged changes"

# Commit if satisfied
git commit -m "Add feature"
```

### Pre-Push Review
```bash
# After several commits
git log --oneline

# Review all changes vs remote
"Compare my branch to origin/main"

# Push if satisfied
git push
```

### Code Review Preparation
```bash
# Before creating PR
"Show diff between my feature-branch and origin/main"

# Review in browser
# Make any final adjustments
# Then create PR
```

## Comparison to Terminal

### Terminal (git diff)
```bash
$ git diff
diff --git a/file.py b/file.py
index 1234567..abcdefg 100644
--- a/file.py
+++ b/file.py
@@ -1,5 +1,6 @@
 def hello():
-    print("Hello")
+    print("Hello World")
+    return True
```

### Browser (view_local_diff)
- ✅ Color-coded changes
- ✅ Syntax highlighting
- ✅ File navigation
- ✅ Dark theme
- ✅ Line numbers
- ✅ Professional formatting

## Technical Details

- **Language**: Python with subprocess module
- **Git Commands**: Standard git CLI commands
- **Output Format**: Unified diff parsed into HTML
- **Browser**: Uses Python's `webbrowser` module
- **File Location**: Temporary HTML files in system temp directory
- **Cleanup**: Temporary files cleaned up by OS

## Limitations

- Requires git to be installed
- Only works with git repositories
- No support for other VCS (SVN, Mercurial, etc.)
- Binary files show metadata only
- Very large diffs may be slow to render

## Future Enhancements

Potential additions (not yet implemented):
- Side-by-side diff view
- File tree navigation
- Search within diffs
- Export to PDF
- Syntax highlighting improvements

---

**Ready to use!** Just restart Cursor and start asking about your local changes.
