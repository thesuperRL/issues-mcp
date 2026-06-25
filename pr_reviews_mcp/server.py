#!/usr/bin/env python3
"""
MCP Server for PR Reviews and Diff Viewing.

This server provides tools for Cursor to check GitHub and Codeberg pull requests
for reviews, change requests, and conversations, as well as view diffs in a
beautiful GitHub-style HTML viewer.

Tools:
    - check_pr_reviews: Get complete review feedback and conversations
    - get_pr_status: Quick summary of PR review status  
    - view_diff: Render remote PR/commit diffs in browser with GitHub-style UI
    - view_local_diff: View local git changes (uncommitted, staged, or vs remote)

Supported Platforms:
    - GitHub (via PyGithub library)
    - Codeberg (via Gitea REST API)
    - Local Git repositories (via git commands)
"""

import os
import tempfile
import webbrowser
import subprocess
from pathlib import Path
from typing import Any, Literal, Optional
from urllib.parse import urlparse
from datetime import datetime

from mcp.server import Server
from mcp.types import Tool, TextContent
import mcp.server.stdio
from github import Github, Auth
import httpx
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Initialize MCP server
server = Server("pr-reviews-mcp")

# Initialize API clients
github_token = os.getenv("GITHUB_TOKEN")
codeberg_token = os.getenv("CODEBERG_TOKEN")
github = Github(auth=Auth.Token(github_token)) if github_token else None


# =============================================================================
# URL PARSING AND PLATFORM DETECTION
# =============================================================================

def detect_platform(url: str) -> Literal["github", "codeberg"]:
    """
    Detect which Git hosting platform a URL belongs to.
    
    Args:
        url: Full URL to a PR or commit
        
    Returns:
        Platform identifier: "github" or "codeberg"
        
    Raises:
        ValueError: If the platform is not supported
        
    Examples:
        >>> detect_platform("https://github.com/owner/repo/pull/123")
        'github'
        >>> detect_platform("https://codeberg.org/owner/repo/pulls/456")
        'codeberg'
    """
    parsed = urlparse(url)
    hostname = parsed.hostname or ""
    
    if "github.com" in hostname:
        return "github"
    elif "codeberg.org" in hostname:
        return "codeberg"
    else:
        raise ValueError(f"Unsupported platform: {hostname}")


def parse_pr_url(url: str) -> tuple[str, str, str, int]:
    """
    Parse a PR URL to extract platform, owner, repository, and PR number.
    
    Args:
        url: Full PR URL from GitHub or Codeberg
        
    Returns:
        Tuple of (platform, owner, repo, pr_number)
        
    Raises:
        ValueError: If the URL format is invalid
        
    Examples:
        >>> parse_pr_url("https://github.com/owner/repo/pull/123")
        ('github', 'owner', 'repo', 123)
        >>> parse_pr_url("https://codeberg.org/owner/repo/pulls/456")
        ('codeberg', 'owner', 'repo', 456)
    """
    platform = detect_platform(url)
    parsed = urlparse(url)
    parts = parsed.path.strip("/").split("/")
    
    if len(parts) >= 4 and parts[2] in ("pull", "pulls"):
        return platform, parts[0], parts[1], int(parts[3])
    
    raise ValueError(f"Invalid PR URL: {url}")


def parse_diff_url(url: str) -> tuple[str, str, str, str, str]:
    """
    Parse a PR or commit URL to extract all components.
    
    Args:
        url: Full URL to a PR or commit
        
    Returns:
        Tuple of (platform, owner, repo, type, identifier)
        where type is "pr" or "commit"
        
    Raises:
        ValueError: If the URL format is invalid
        
    Examples:
        >>> parse_diff_url("https://github.com/owner/repo/pull/123")
        ('github', 'owner', 'repo', 'pr', '123')
        >>> parse_diff_url("https://github.com/owner/repo/commit/abc123")
        ('github', 'owner', 'repo', 'commit', 'abc123')
    """
    platform = detect_platform(url)
    parsed = urlparse(url)
    parts = parsed.path.strip("/").split("/")
    
    if len(parts) >= 4:
        owner, repo = parts[0], parts[1]
        url_type = parts[2]
        identifier = parts[3]
        
        if url_type in ("pull", "pulls"):
            return platform, owner, repo, "pr", identifier
        elif url_type == "commit":
            return platform, owner, repo, "commit", identifier
    
    raise ValueError(f"Invalid PR or commit URL: {url}")


# =============================================================================
# GITHUB API - PR REVIEWS AND DATA
# =============================================================================

async def fetch_github_pr(owner: str, repo: str, pr_number: int, pr_url: str) -> dict:
    """
    Fetch comprehensive PR data from GitHub including reviews and comments.
    
    Args:
        owner: Repository owner username
        repo: Repository name
        pr_number: Pull request number
        pr_url: Full PR URL for reference
        
    Returns:
        Dictionary containing:
            - pr_title: PR title
            - pr_number: PR number
            - pr_state: open/closed/merged
            - pr_url: Full URL
            - reviews: List of all reviews
            - review_comments: Code-level comments
            - issue_comments: General discussion comments
            - change_requests: Filtered reviews requesting changes
            
    Raises:
        ValueError: If GITHUB_TOKEN is not configured
        Exception: If the API request fails
    """
    if not github:
        raise ValueError("GITHUB_TOKEN not configured")
    
    repository = github.get_repo(f"{owner}/{repo}")
    pr = repository.get_pull(pr_number)
    
    result = {
        "pr_title": pr.title,
        "pr_number": pr_number,
        "pr_state": pr.state,
        "pr_url": pr_url,
        "reviews": [],
        "review_comments": [],
        "issue_comments": [],
        "change_requests": []
    }
    
    # Fetch all reviews
    for review in pr.get_reviews():
        review_data = {
            "reviewer": review.user.login,
            "state": review.state,
            "body": review.body,
            "submitted_at": review.submitted_at.isoformat() if review.submitted_at else None
        }
        result["reviews"].append(review_data)
        
        if review.state == "CHANGES_REQUESTED":
            result["change_requests"].append(review_data)
    
    # Fetch code-level review comments
    for comment in pr.get_review_comments():
        result["review_comments"].append({
            "author": comment.user.login,
            "body": comment.body,
            "path": comment.path,
            "line": comment.line,
            "created_at": comment.created_at.isoformat() if comment.created_at else None,
            "in_reply_to": comment.in_reply_to_id
        })
    
    # Fetch general issue comments
    for comment in pr.get_issue_comments():
        result["issue_comments"].append({
            "author": comment.user.login,
            "body": comment.body,
            "created_at": comment.created_at.isoformat() if comment.created_at else None
        })
    
    return result


async def fetch_github_diff(owner: str, repo: str, diff_type: str, identifier: str) -> str:
    """
    Fetch unified diff from GitHub for a PR or commit.
    
    Args:
        owner: Repository owner username
        repo: Repository name
        diff_type: Type of diff - "pr" or "commit"
        identifier: PR number or commit SHA
        
    Returns:
        Unified diff text in standard diff format
        
    Raises:
        ValueError: If GITHUB_TOKEN is not configured
        Exception: If the API request fails
    """
    if not github:
        raise ValueError("GITHUB_TOKEN not configured")
    
    repository = github.get_repo(f"{owner}/{repo}")
    
    if diff_type == "pr":
        # Get PR diff via API
        pr = repository.get_pull(int(identifier))
        import requests
        headers = {"Authorization": f"token {github_token}"}
        response = requests.get(pr.diff_url, headers=headers)
        response.raise_for_status()
        return response.text
    else:
        # Get commit diff via API
        import requests
        diff_url = f"https://api.github.com/repos/{owner}/{repo}/commits/{identifier}"
        headers = {
            "Authorization": f"token {github_token}",
            "Accept": "application/vnd.github.v3.diff"
        }
        response = requests.get(diff_url, headers=headers)
        response.raise_for_status()
        return response.text


# =============================================================================
# CODEBERG API - PR REVIEWS AND DATA
# =============================================================================

async def fetch_codeberg_pr(owner: str, repo: str, pr_number: int, pr_url: str) -> dict:
    """
    Fetch comprehensive PR data from Codeberg using Gitea API.
    
    Args:
        owner: Repository owner username
        repo: Repository name
        pr_number: Pull request number
        pr_url: Full PR URL for reference
        
    Returns:
        Dictionary with same structure as fetch_github_pr
        
    Raises:
        ValueError: If CODEBERG_TOKEN is not configured
        Exception: If the API request fails
    """
    if not codeberg_token:
        raise ValueError("CODEBERG_TOKEN not configured")
    
    base_url = "https://codeberg.org/api/v1"
    headers = {"Authorization": f"token {codeberg_token}"}
    
    async with httpx.AsyncClient() as client:
        # Get PR details
        pr_resp = await client.get(
            f"{base_url}/repos/{owner}/{repo}/pulls/{pr_number}",
            headers=headers
        )
        pr_resp.raise_for_status()
        pr_data = pr_resp.json()
        
        result = {
            "pr_title": pr_data["title"],
            "pr_number": pr_number,
            "pr_state": pr_data["state"],
            "pr_url": pr_url,
            "reviews": [],
            "review_comments": [],
            "issue_comments": [],
            "change_requests": []
        }
        
        # Get reviews
        reviews_resp = await client.get(
            f"{base_url}/repos/{owner}/{repo}/pulls/{pr_number}/reviews",
            headers=headers
        )
        if reviews_resp.status_code == 200:
            for review in reviews_resp.json():
                review_data = {
                    "reviewer": review["user"]["login"],
                    "state": review["state"],
                    "body": review["body"] or "",
                    "submitted_at": review["submitted_at"]
                }
                result["reviews"].append(review_data)
                
                if review["state"] == "REQUEST_CHANGES":
                    result["change_requests"].append(review_data)
        
        # Get review comments (code-level)
        comments_resp = await client.get(
            f"{base_url}/repos/{owner}/{repo}/pulls/{pr_number}/reviews/comments",
            headers=headers
        )
        if comments_resp.status_code == 200:
            for comment in comments_resp.json():
                result["review_comments"].append({
                    "author": comment["user"]["login"],
                    "body": comment["body"],
                    "path": comment["path"],
                    "line": comment.get("new_position") or comment.get("position", 0),
                    "created_at": comment["created_at"],
                    "in_reply_to": comment.get("in_reply_to_id")
                })
        
        # Get issue comments (general discussion)
        issue_comments_resp = await client.get(
            f"{base_url}/repos/{owner}/{repo}/issues/{pr_number}/comments",
            headers=headers
        )
        if issue_comments_resp.status_code == 200:
            for comment in issue_comments_resp.json():
                result["issue_comments"].append({
                    "author": comment["user"]["login"],
                    "body": comment["body"],
                    "created_at": comment["created_at"]
                })
        
        return result


async def fetch_codeberg_diff(owner: str, repo: str, diff_type: str, identifier: str) -> str:
    """
    Fetch unified diff from Codeberg using Gitea API.
    
    Args:
        owner: Repository owner username
        repo: Repository name
        diff_type: Type of diff - "pr" or "commit"
        identifier: PR number or commit SHA
        
    Returns:
        Unified diff text in standard diff format
        
    Raises:
        ValueError: If CODEBERG_TOKEN is not configured
        Exception: If the API request fails
    """
    if not codeberg_token:
        raise ValueError("CODEBERG_TOKEN not configured")
    
    base_url = "https://codeberg.org/api/v1"
    headers = {"Authorization": f"token {codeberg_token}"}
    
    async with httpx.AsyncClient() as client:
        if diff_type == "pr":
            url = f"{base_url}/repos/{owner}/{repo}/pulls/{identifier}.diff"
        else:
            url = f"{base_url}/repos/{owner}/{repo}/git/commits/{identifier}.diff"
        
        response = await client.get(url, headers=headers)
        response.raise_for_status()
        return response.text


# =============================================================================
# DIFF HTML GENERATION
# =============================================================================

def parse_unified_diff(diff_text: str) -> list[dict]:
    """
    Parse unified diff text into structured file/hunk data.
    
    Args:
        diff_text: Raw unified diff output
        
    Returns:
        List of file dictionaries, each containing:
            - file: filename path
            - hunks: list of change hunks with header and lines
            
    Example structure:
        [
            {
                'file': 'src/main.py',
                'hunks': [
                    {
                        'header': '@@ -10,5 +10,7 @@',
                        'lines': ['+new line', '-old line', ' context']
                    }
                ]
            }
        ]
    """
    files = []
    current_file = None
    current_hunks = []
    
    for line in diff_text.split('\n'):
        if line.startswith('diff --git'):
            # Save previous file if exists
            if current_file:
                files.append({'file': current_file, 'hunks': current_hunks})
            
            # Extract new filename
            parts = line.split(' ')
            filename = parts[2][2:] if len(parts) > 2 else "unknown"
            current_file = filename
            current_hunks = []
            
        elif line.startswith('@@'):
            # New hunk header
            current_hunks.append({'header': line, 'lines': []})
            
        elif current_hunks and (line.startswith('+') or line.startswith('-') or line.startswith(' ')):
            # Add line to current hunk
            current_hunks[-1]['lines'].append(line)
    
    # Save last file
    if current_file:
        files.append({'file': current_file, 'hunks': current_hunks})
    
    return files


def generate_diff_html(diff_text: str, title: str, url: str) -> str:
    """
    Generate beautiful GitHub-style HTML for diff viewing.
    
    Args:
        diff_text: Raw unified diff text
        title: Title to display in header (e.g., "owner/repo - PR #123")
        url: URL to link back to the platform
        
    Returns:
        Complete HTML document as string
        
    Features:
        - GitHub dark theme styling
        - Color-coded additions (green) and deletions (red)
        - File-by-file organization
        - Hunk headers with line numbers
        - Monospace font for code
    """
    files = parse_unified_diff(diff_text)
    
    # Start HTML with header and styles
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title}</title>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        
        body {{
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif;
            background: #0d1117;
            color: #c9d1d9;
            padding: 20px;
            line-height: 1.5;
        }}
        
        .header {{
            background: #161b22;
            border: 1px solid #30363d;
            border-radius: 6px;
            padding: 16px;
            margin-bottom: 20px;
        }}
        
        .header h1 {{
            font-size: 24px;
            margin-bottom: 8px;
            color: #58a6ff;
        }}
        
        .header a {{
            color: #58a6ff;
            text-decoration: none;
        }}
        
        .header a:hover {{
            text-decoration: underline;
        }}
        
        .file {{
            background: #161b22;
            border: 1px solid #30363d;
            border-radius: 6px;
            margin-bottom: 16px;
            overflow: hidden;
        }}
        
        .file-header {{
            background: #161b22;
            border-bottom: 1px solid #30363d;
            padding: 10px 16px;
            font-family: ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, monospace;
            font-size: 14px;
            font-weight: 600;
        }}
        
        .hunk-header {{
            background: #1f6feb20;
            border-top: 1px solid #30363d;
            padding: 8px 16px;
            font-family: ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, monospace;
            font-size: 12px;
            color: #8b949e;
        }}
        
        .diff-line {{
            font-family: ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, monospace;
            font-size: 12px;
            padding: 2px 16px;
            white-space: pre-wrap;
            word-break: break-all;
        }}
        
        .diff-line.addition {{
            background: #23863a10;
            color: #3fb950;
        }}
        
        .diff-line.addition::before {{
            content: "+";
            margin-right: 8px;
            color: #3fb950;
        }}
        
        .diff-line.deletion {{
            background: #da363320;
            color: #f85149;
        }}
        
        .diff-line.deletion::before {{
            content: "-";
            margin-right: 8px;
            color: #f85149;
        }}
        
        .diff-line.context {{
            color: #c9d1d9;
        }}
        
        .diff-line.context::before {{
            content: " ";
            margin-right: 8px;
        }}
        
        .stats {{
            color: #8b949e;
            font-size: 14px;
            margin-bottom: 8px;
        }}
    </style>
</head>
<body>
    <div class="header">
        <h1>Diff Viewer</h1>
        <div class="stats">
            {len(files)} file(s) changed
        </div>
        {f'<a href="{url}" target="_blank">View on platform →</a>' if url.startswith(('http://', 'https://')) else ''}
    </div>
"""
    
    # Add each file section
    for file_data in files:
        html += f"""
    <div class="file">
        <div class="file-header">{file_data['file']}</div>
"""
        # Add each hunk in the file
        for hunk in file_data['hunks']:
            html += f'        <div class="hunk-header">{hunk["header"]}</div>\n'
            
            # Add each line in the hunk
            for line in hunk['lines']:
                if line.startswith('+'):
                    css_class = 'addition'
                    content = line[1:]
                elif line.startswith('-'):
                    css_class = 'deletion'
                    content = line[1:]
                else:
                    css_class = 'context'
                    content = line[1:] if line.startswith(' ') else line
                
                # Escape HTML special characters
                content = content.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
                html += f'        <div class="diff-line {css_class}">{content}</div>\n'
        
        html += '    </div>\n'
    
    html += """
</body>
</html>
"""
    return html


# =============================================================================
# LOCAL GIT OPERATIONS
# =============================================================================

def find_git_root(start_path: str) -> Optional[str]:
    """
    Find the root directory of a git repository.
    
    Args:
        start_path: Directory to start searching from
        
    Returns:
        Path to git root directory, or None if not in a git repo
        
    Example:
        >>> find_git_root("/Users/name/projects/myrepo/src")
        '/Users/name/projects/myrepo'
    """
    current = Path(start_path).resolve()
    
    # Check up to root directory
    while current != current.parent:
        if (current / ".git").exists():
            return str(current)
        current = current.parent
    
    return None


def get_local_diff(
    repo_path: str,
    diff_type: Literal["uncommitted", "staged", "branch"],
    branch: Optional[str] = None
) -> str:
    """
    Get diff from local git repository.
    
    Args:
        repo_path: Path to the git repository
        diff_type: Type of diff to generate:
            - "uncommitted": Working directory changes (not staged)
            - "staged": Staged changes ready to commit
            - "branch": Compare current branch to remote branch
        branch: Remote branch to compare against (for diff_type="branch")
                Defaults to "origin/main" or "origin/master"
        
    Returns:
        Unified diff text
        
    Raises:
        ValueError: If not a valid git repository
        subprocess.CalledProcessError: If git command fails
        
    Examples:
        >>> get_local_diff("/path/to/repo", "uncommitted")
        'diff --git a/file.py b/file.py...'
        
        >>> get_local_diff("/path/to/repo", "branch", "origin/develop")
        'diff --git a/feature.py b/feature.py...'
    """
    git_root = find_git_root(repo_path)
    if not git_root:
        raise ValueError(f"Not a git repository: {repo_path}")
    
    # Determine git diff command based on type
    if diff_type == "uncommitted":
        # Show unstaged changes in working directory
        cmd = ["git", "diff"]
    elif diff_type == "staged":
        # Show staged changes
        cmd = ["git", "diff", "--cached"]
    else:  # branch
        # Compare to remote branch
        if not branch:
            # Try to detect default branch
            try:
                # Get current branch
                current = subprocess.run(
                    ["git", "rev-parse", "--abbrev-ref", "HEAD"],
                    cwd=git_root,
                    capture_output=True,
                    text=True,
                    check=True
                )
                current_branch = current.stdout.strip()
                
                # Try origin/main first, fall back to origin/master
                for default in ["origin/main", "origin/master"]:
                    check = subprocess.run(
                        ["git", "rev-parse", "--verify", default],
                        cwd=git_root,
                        capture_output=True,
                        text=True
                    )
                    if check.returncode == 0:
                        branch = default
                        break
                
                if not branch:
                    branch = f"origin/{current_branch}"
            except subprocess.CalledProcessError:
                branch = "origin/main"
        
        cmd = ["git", "diff", branch]
    
    # Run git diff command
    result = subprocess.run(
        cmd,
        cwd=git_root,
        capture_output=True,
        text=True,
        check=True
    )
    
    return result.stdout


def get_repo_info(repo_path: str) -> dict:
    """
    Get information about the git repository.
    
    Args:
        repo_path: Path to the git repository
        
    Returns:
        Dictionary containing:
            - current_branch: Name of current branch
            - remote_url: URL of origin remote (if exists)
            - has_changes: Whether there are uncommitted changes
            - has_staged: Whether there are staged changes
            
    Raises:
        ValueError: If not a valid git repository
    """
    git_root = find_git_root(repo_path)
    if not git_root:
        raise ValueError(f"Not a git repository: {repo_path}")
    
    info = {}
    
    # Get current branch
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--abbrev-ref", "HEAD"],
            cwd=git_root,
            capture_output=True,
            text=True,
            check=True
        )
        info["current_branch"] = result.stdout.strip()
    except subprocess.CalledProcessError:
        info["current_branch"] = "unknown"
    
    # Get remote URL
    try:
        result = subprocess.run(
            ["git", "config", "--get", "remote.origin.url"],
            cwd=git_root,
            capture_output=True,
            text=True,
            check=True
        )
        info["remote_url"] = result.stdout.strip()
    except subprocess.CalledProcessError:
        info["remote_url"] = None
    
    # Check for uncommitted changes
    result = subprocess.run(
        ["git", "diff", "--quiet"],
        cwd=git_root,
        capture_output=True
    )
    info["has_changes"] = result.returncode != 0
    
    # Check for staged changes
    result = subprocess.run(
        ["git", "diff", "--cached", "--quiet"],
        cwd=git_root,
        capture_output=True
    )
    info["has_staged"] = result.returncode != 0
    
    return info


# =============================================================================
# MCP TOOL HANDLERS
# =============================================================================

async def check_pr_reviews(pr_url: str) -> list[TextContent]:
    """
    Check a PR for all reviews, change requests, and conversations.
    
    This tool fetches comprehensive review data including all review states,
    code-level comments, and general discussion threads.
    
    Args:
        pr_url: Full URL to a GitHub or Codeberg pull request
        
    Returns:
        List containing a TextContent with formatted markdown output
        
    Output includes:
        - PR title and state
        - Change requests with reviewer feedback
        - All reviews (approved/changes requested/commented)
        - Code review comments with file paths and line numbers
        - General PR conversation comments
    """
    try:
        platform, owner, repo, pr_number = parse_pr_url(pr_url)
        
        # Fetch PR data from appropriate platform
        if platform == "github":
            result = await fetch_github_pr(owner, repo, pr_number, pr_url)
        else:  # codeberg
            result = await fetch_codeberg_pr(owner, repo, pr_number, pr_url)
        
        # Format output
        output = f"# PR Review Summary: {result['pr_title']}\n\n"
        output += f"**PR #{pr_number}** | State: {result['pr_state']}\n"
        output += f"URL: {pr_url}\n\n"
        
        # Change requests section
        if result["change_requests"]:
            output += f"## ⚠️ Change Requests ({len(result['change_requests'])})\n\n"
            for cr in result["change_requests"]:
                output += f"### {cr['reviewer']} requested changes\n"
                if cr['body']:
                    output += f"{cr['body']}\n\n"
        else:
            output += "## ✅ No Change Requests\n\n"
        
        # All reviews
        output += f"## Reviews ({len(result['reviews'])})\n\n"
        for review in result["reviews"]:
            emoji = {
                "APPROVED": "✅", 
                "CHANGES_REQUESTED": "❌", 
                "REQUEST_CHANGES": "❌",
                "COMMENTED": "💬"
            }.get(review["state"], "📝")
            output += f"- {emoji} **{review['reviewer']}**: {review['state']}\n"
            if review['body']:
                output += f"  > {review['body']}\n"
        
        # Review comments
        if result["review_comments"]:
            output += f"\n## Code Review Comments ({len(result['review_comments'])})\n\n"
            for comment in result["review_comments"]:
                output += f"- **{comment['author']}** on `{comment['path']}:{comment['line']}`\n"
                output += f"  > {comment['body']}\n\n"
        
        # Issue comments
        if result["issue_comments"]:
            output += f"\n## General Comments ({len(result['issue_comments'])})\n\n"
            for comment in result["issue_comments"]:
                output += f"- **{comment['author']}**: {comment['body']}\n\n"
        
        return [TextContent(type="text", text=output)]
        
    except Exception as e:
        return [TextContent(type="text", text=f"Error checking PR reviews: {str(e)}")]


async def get_pr_status(pr_url: str) -> list[TextContent]:
    """
    Get a quick summary of a PR's review status.
    
    This tool provides a concise overview without fetching detailed comment text,
    ideal for quick status checks.
    
    Args:
        pr_url: Full URL to a GitHub or Codeberg pull request
        
    Returns:
        List containing a TextContent with status summary
        
    Output includes:
        - Platform and PR state
        - Number of approvals
        - Number of change requests
        - Comment counts
        - List of reviewers requesting changes
    """
    try:
        platform, owner, repo, pr_number = parse_pr_url(pr_url)
        
        # Fetch PR data from appropriate platform
        if platform == "github":
            result = await fetch_github_pr(owner, repo, pr_number, pr_url)
        else:  # codeberg
            result = await fetch_codeberg_pr(owner, repo, pr_number, pr_url)
        
        # Count reviews by type
        change_requests = [r for r in result["reviews"] 
                          if r["state"] in ("CHANGES_REQUESTED", "REQUEST_CHANGES")]
        approvals = [r for r in result["reviews"] if r["state"] == "APPROVED"]
        
        # Format output
        output = f"# PR Status: {result['pr_title']}\n\n"
        output += f"**Platform**: {platform.title()}\n"
        output += f"**State**: {result['pr_state']}\n"
        output += f"**Approvals**: {len(approvals)}\n"
        output += f"**Change Requests**: {len(change_requests)}\n"
        output += f"**Code Comments**: {len(result['review_comments'])}\n"
        output += f"**Discussion Comments**: {len(result['issue_comments'])}\n\n"
        
        if change_requests:
            output += "### Reviewers Requesting Changes:\n"
            for cr in change_requests:
                output += f"- {cr['reviewer']}\n"
        
        return [TextContent(type="text", text=output)]
        
    except Exception as e:
        return [TextContent(type="text", text=f"Error getting PR status: {str(e)}")]


async def view_diff(url: str) -> list[TextContent]:
    """
    Render a PR or commit diff in a beautiful GitHub-style HTML viewer.
    
    This tool fetches the diff, generates an HTML page with GitHub-style
    dark theme and syntax highlighting, saves it to a temp file, and
    automatically opens it in the default browser.
    
    Args:
        url: Full URL to a PR or commit on GitHub or Codeberg
        
    Returns:
        List containing a TextContent with success message and file path
        
    Features:
        - GitHub dark theme with color-coded changes
        - Green background for additions
        - Red background for deletions
        - File-by-file organization
        - Hunk headers with line numbers
        - Automatic browser launch
    """
    try:
        platform, owner, repo, diff_type, identifier = parse_diff_url(url)
        
        # Fetch diff from appropriate platform
        if platform == "github":
            diff_text = await fetch_github_diff(owner, repo, diff_type, identifier)
        else:  # codeberg
            diff_text = await fetch_codeberg_diff(owner, repo, diff_type, identifier)
        
        # Generate title
        title = f"{owner}/{repo} - {'PR' if diff_type == 'pr' else 'Commit'} #{identifier}"
        
        # Generate HTML
        html_content = generate_diff_html(diff_text, title, url)
        
        # Save to temporary file
        with tempfile.NamedTemporaryFile(
            mode='w', 
            suffix='.html', 
            delete=False, 
            encoding='utf-8'
        ) as f:
            f.write(html_content)
            temp_path = f.name
        
        # Open in browser
        webbrowser.open(f'file://{temp_path}')
        
        return [TextContent(
            type="text",
            text=f"✅ Opened diff viewer in browser\n\n"
                 f"**{title}**\n\n"
                 f"File: {temp_path}\n\n"
                 f"The diff is now displayed in your browser with GitHub-style formatting."
        )]
        
    except Exception as e:
        return [TextContent(type="text", text=f"Error viewing diff: {str(e)}")]


async def view_local_diff(
    repo_path: str,
    diff_type: str = "uncommitted",
    branch: Optional[str] = None
) -> list[TextContent]:
    """
    View local git changes in a beautiful GitHub-style HTML viewer.
    
    This tool generates diffs from your local git repository and displays
    them in the browser. Useful for reviewing your work before committing.
    
    Args:
        repo_path: Path to git repository (can be any directory inside the repo)
        diff_type: Type of diff to view:
            - "uncommitted": Working directory changes (not staged)
            - "staged": Staged changes ready to commit
            - "branch": Compare current branch to remote branch
        branch: Remote branch to compare against (only for diff_type="branch")
                If not specified, compares to origin/main or origin/master
        
    Returns:
        List containing a TextContent with success message and file path
        
    Features:
        - Same GitHub-style UI as remote diffs
        - View uncommitted changes before committing
        - Review staged changes before pushing
        - Compare local branch to remote
        - No network request needed
        
    Examples:
        - "Show me my uncommitted changes"
        - "View my staged changes"
        - "Compare my branch to origin/main"
    """
    try:
        # Validate diff type
        if diff_type not in ("uncommitted", "staged", "branch"):
            return [TextContent(
                type="text",
                text=f"Invalid diff_type: {diff_type}. Must be 'uncommitted', 'staged', or 'branch'"
            )]
        
        # Get repository info
        repo_info = get_repo_info(repo_path)
        
        # Check if there are changes to show
        if diff_type == "uncommitted" and not repo_info["has_changes"]:
            return [TextContent(
                type="text",
                text="✅ No uncommitted changes in the working directory"
            )]
        
        if diff_type == "staged" and not repo_info["has_staged"]:
            return [TextContent(
                type="text",
                text="✅ No staged changes"
            )]
        
        # Get the diff
        diff_text = get_local_diff(repo_path, diff_type, branch)  # type: ignore
        
        if not diff_text.strip():
            return [TextContent(
                type="text",
                text=f"✅ No changes to display for {diff_type} diff"
            )]
        
        # Generate title based on diff type
        if diff_type == "uncommitted":
            title = f"Uncommitted Changes - {repo_info['current_branch']}"
            url_display = "Local Working Directory"
        elif diff_type == "staged":
            title = f"Staged Changes - {repo_info['current_branch']}"
            url_display = "Local Staging Area"
        else:  # branch
            compare_branch = branch or "origin/main or origin/master"
            title = f"{repo_info['current_branch']} vs {compare_branch}"
            url_display = f"Branch Comparison"
        
        # Generate HTML (use empty string for URL since it's local)
        html_content = generate_diff_html(diff_text, title, url_display)
        
        # Save to temporary file
        with tempfile.NamedTemporaryFile(
            mode='w',
            suffix='.html',
            delete=False,
            encoding='utf-8'
        ) as f:
            f.write(html_content)
            temp_path = f.name
        
        # Open in browser
        webbrowser.open(f'file://{temp_path}')
        
        return [TextContent(
            type="text",
            text=f"✅ Opened diff viewer in browser\n\n"
                 f"**{title}**\n\n"
                 f"Repository: {find_git_root(repo_path)}\n"
                 f"Branch: {repo_info['current_branch']}\n"
                 f"File: {temp_path}\n\n"
                 f"Your local changes are now displayed in the browser with GitHub-style formatting."
        )]
        
    except ValueError as e:
        return [TextContent(type="text", text=f"Error: {str(e)}")]
    except subprocess.CalledProcessError as e:
        return [TextContent(
            type="text",
            text=f"Git error: {e.stderr if e.stderr else str(e)}"
        )]
    except Exception as e:
        return [TextContent(type="text", text=f"Error viewing local diff: {str(e)}")]


# =============================================================================
# MCP SERVER SETUP
# =============================================================================

@server.list_tools()
async def list_tools() -> list[Tool]:
    """
    List all available MCP tools.
    
    Returns:
        List of Tool objects with schemas for Cursor to use
    """
    return [
        Tool(
            name="check_pr_reviews",
            description=(
                "Check a GitHub or Codeberg PR for change requests, review comments, "
                "and conversations. Returns all review feedback and discussion threads."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "pr_url": {
                        "type": "string",
                        "description": (
                            "Full PR URL (e.g., https://github.com/owner/repo/pull/123 "
                            "or https://codeberg.org/owner/repo/pulls/123)"
                        )
                    }
                },
                "required": ["pr_url"]
            }
        ),
        Tool(
            name="get_pr_status",
            description=(
                "Get a quick summary of a PR's review status including approval state "
                "and unresolved conversations."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "pr_url": {
                        "type": "string",
                        "description": "Full PR URL (GitHub or Codeberg)"
                    }
                },
                "required": ["pr_url"]
            }
        ),
        Tool(
            name="view_diff",
            description=(
                "Render a PR or commit diff in a beautiful GitHub-style HTML viewer "
                "and open it in the browser. Shows all file changes with syntax highlighting."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "url": {
                        "type": "string",
                        "description": (
                            "PR URL (e.g., https://github.com/owner/repo/pull/123) "
                            "or commit URL (e.g., https://github.com/owner/repo/commit/abc123)"
                        )
                    }
                },
                "required": ["url"]
            }
        ),
        Tool(
            name="view_local_diff",
            description=(
                "View local git changes in a beautiful GitHub-style HTML viewer. "
                "Shows uncommitted changes, staged changes, or compares local branch to remote."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "repo_path": {
                        "type": "string",
                        "description": "Path to git repository (any directory inside the repo works)"
                    },
                    "diff_type": {
                        "type": "string",
                        "enum": ["uncommitted", "staged", "branch"],
                        "description": (
                            "Type of diff: 'uncommitted' (working dir changes), "
                            "'staged' (changes ready to commit), "
                            "'branch' (compare to remote branch)"
                        ),
                        "default": "uncommitted"
                    },
                    "branch": {
                        "type": "string",
                        "description": (
                            "Remote branch to compare against (only for diff_type='branch'). "
                            "Defaults to origin/main or origin/master if not specified"
                        )
                    }
                },
                "required": ["repo_path"]
            }
        )
    ]


@server.call_tool()
async def call_tool(name: str, arguments: Any) -> list[TextContent]:
    """
    Route tool calls to appropriate handler functions.
    
    Args:
        name: Name of the tool to call
        arguments: Dictionary of arguments for the tool
        
    Returns:
        List of TextContent responses from the tool handler
        
    Raises:
        ValueError: If the tool name is not recognized
    """
    if name == "check_pr_reviews":
        return await check_pr_reviews(arguments["pr_url"])
    elif name == "get_pr_status":
        return await get_pr_status(arguments["pr_url"])
    elif name == "view_diff":
        return await view_diff(arguments["url"])
    elif name == "view_local_diff":
        return await view_local_diff(
            arguments["repo_path"],
            arguments.get("diff_type", "uncommitted"),
            arguments.get("branch")
        )
    else:
        raise ValueError(f"Unknown tool: {name}")


async def run_server():
    """Run the MCP server with stdio transport."""
    async with mcp.server.stdio.stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            server.create_initialization_options()
        )


def main():
    """
    Run the MCP server using stdio transport.
    
    This starts the server and handles communication with Cursor via
    standard input/output streams.
    """
    import asyncio
    asyncio.run(run_server())


if __name__ == "__main__":
    main()
