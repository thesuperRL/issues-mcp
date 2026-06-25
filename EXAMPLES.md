# Usage Examples

Once the MCP server is configured in Cursor, you can ask questions about PRs naturally. The AI will automatically use the MCP tools to fetch the data.

## Example Queries

### Check Change Requests

```
Check https://github.com/torvalds/linux/pull/123 for change requests
```

**What happens:** Cursor calls `check_pr_reviews` and shows all reviews, change requests, code comments, and discussion threads.

### Quick Status Check

```
What's the review status of https://codeberg.org/forgejo/forgejo/pulls/456?
```

**What happens:** Cursor calls `get_pr_status` and shows approval count, change request count, and comment counts.

### Codeberg PR Analysis

```
Show me all conversations on this PR: https://codeberg.org/owner/repo/pulls/789
```

**What happens:** Fetches complete PR review data from Codeberg using the Gitea API.

### Multiple PRs

```
Compare the review status of these two PRs:
- https://github.com/owner/repo1/pull/10
- https://codeberg.org/owner/repo2/pulls/20
```

**What happens:** Cursor calls the tools twice and presents a comparison.

### View PR Diff

```
Show me the diff for https://github.com/owner/repo/pull/123
```

**What happens:** Cursor calls `view_diff` and opens a beautiful GitHub-style HTML diff viewer in your browser.

### View Commit Diff

```
View changes in https://codeberg.org/owner/repo/commit/abc123def
```

**What happens:** Fetches the commit diff and displays it in browser with syntax highlighting.

### View Local Uncommitted Changes

```
Show me my uncommitted changes
```

**What happens:** Cursor calls `view_local_diff` with the current repository path and opens a diff viewer showing all working directory changes.

### View Staged Changes

```
View my staged changes
```

**What happens:** Shows all changes that have been staged with `git add`, ready to commit.

### Compare Branch to Remote

```
Compare my branch to origin/main
```

**What happens:** Shows the diff between your current branch and the remote main branch.

## Tool Outputs

### `check_pr_reviews` Output

```markdown
# PR Review Summary: Add new feature

**PR #123** | State: open
URL: https://github.com/owner/repo/pull/123

## ⚠️ Change Requests (1)

### alice requested changes
Please add tests for the new functionality

## Reviews (3)

- ❌ **alice**: CHANGES_REQUESTED
  > Please add tests for the new functionality
- ✅ **bob**: APPROVED
- 💬 **charlie**: COMMENTED
  > Looks good overall

## Code Review Comments (2)

- **alice** on `src/main.py:45`
  > This function could be simplified

- **bob** on `tests/test_main.py:12`
  > Add edge case test here

## General Comments (1)

- **charlie**: When can we merge this?
```

### `get_pr_status` Output

```markdown
# PR Status: Add new feature

**Platform**: GitHub
**State**: open
**Approvals**: 1
**Change Requests**: 1
**Code Comments**: 2
**Discussion Comments**: 1

### Reviewers Requesting Changes:
- alice
```

### `view_diff` Output

Opens an HTML file in your browser that looks like:

- **Dark GitHub theme** - Beautiful syntax highlighting
- **File-by-file view** - Each changed file in its own section
- **Color-coded changes** - Green for additions, red for deletions
- **Line numbers** - Easy to reference specific changes
- **Hunk headers** - Shows which functions/sections changed

The HTML file is saved to a temporary location and automatically opened.

## Tips

1. **Just paste the URL** - You can paste a PR or commit URL directly and ask "show me the diff"

2. **Natural language** - Ask questions naturally: "Are there any blocking reviews on this PR?"

3. **View and review together** - First view the diff, then check reviews: "Show me the diff and check for change requests"

4. **Cross-platform** - Works seamlessly with both GitHub and Codeberg URLs

5. **Private repos** - Make sure your token has access to the repository

6. **Diff any commit** - Works with both PR URLs and individual commit URLs

7. **Local git diffs** - View your uncommitted or staged changes before committing

8. **Branch comparison** - Compare your local branch to remote branches
