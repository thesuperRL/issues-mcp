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

## Tips

1. **Just paste the URL** - You can paste a PR URL directly and ask "what's the review status?"

2. **Natural language** - Ask questions naturally: "Are there any blocking reviews on this PR?"

3. **Follow-up questions** - After checking a PR, ask: "What files need changes?" or "Who requested changes?"

4. **Cross-platform** - Works seamlessly with both GitHub and Codeberg URLs

5. **Private repos** - Make sure your token has access to the repository
