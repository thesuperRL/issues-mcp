#!/usr/bin/env python3
"""MCP server for checking PR change requests and conversations."""

import os
from typing import Any, Literal
from urllib.parse import urlparse
from datetime import datetime

from mcp.server import Server
from mcp.types import Tool, TextContent
import mcp.server.stdio
from github import Github, Auth
import httpx
from dotenv import load_dotenv

load_dotenv()

server = Server("pr-reviews-mcp")

# Initialize clients
github_token = os.getenv("GITHUB_TOKEN")
codeberg_token = os.getenv("CODEBERG_TOKEN")

github = Github(auth=Auth.Token(github_token)) if github_token else None


def detect_platform(url: str) -> Literal["github", "codeberg"]:
    """Detect which platform the PR URL is from."""
    parsed = urlparse(url)
    hostname = parsed.hostname or ""
    
    if "github.com" in hostname:
        return "github"
    elif "codeberg.org" in hostname:
        return "codeberg"
    else:
        raise ValueError(f"Unsupported platform: {hostname}")


def parse_pr_url(url: str) -> tuple[str, str, str, int]:
    """Parse PR URL to extract platform, owner, repo, and PR number."""
    # Example: https://github.com/owner/repo/pull/123
    # Example: https://codeberg.org/owner/repo/pulls/123
    platform = detect_platform(url)
    parsed = urlparse(url)
    parts = parsed.path.strip("/").split("/")
    
    if len(parts) >= 4 and parts[2] in ("pull", "pulls"):
        return platform, parts[0], parts[1], int(parts[3])
    
    raise ValueError(f"Invalid PR URL: {url}")


@server.list_tools()
async def list_tools() -> list[Tool]:
    """List available MCP tools."""
    return [
        Tool(
            name="check_pr_reviews",
            description="Check a GitHub or Codeberg PR for change requests, review comments, and conversations. Returns all review feedback and discussion threads.",
            inputSchema={
                "type": "object",
                "properties": {
                    "pr_url": {
                        "type": "string",
                        "description": "Full PR URL (e.g., https://github.com/owner/repo/pull/123 or https://codeberg.org/owner/repo/pulls/123)"
                    }
                },
                "required": ["pr_url"]
            }
        ),
        Tool(
            name="get_pr_status",
            description="Get a quick summary of a PR's review status including approval state and unresolved conversations.",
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
        )
    ]


@server.call_tool()
async def call_tool(name: str, arguments: Any) -> list[TextContent]:
    """Handle tool execution."""
    
    if name == "check_pr_reviews":
        return await check_pr_reviews(arguments["pr_url"])
    elif name == "get_pr_status":
        return await get_pr_status(arguments["pr_url"])
    else:
        raise ValueError(f"Unknown tool: {name}")


async def fetch_github_pr(owner: str, repo: str, pr_number: int, pr_url: str) -> dict:
    """Fetch PR data from GitHub."""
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
    
    # Get all reviews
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
    
    # Get review comments (code-level comments)
    for comment in pr.get_review_comments():
        result["review_comments"].append({
            "author": comment.user.login,
            "body": comment.body,
            "path": comment.path,
            "line": comment.line,
            "created_at": comment.created_at.isoformat() if comment.created_at else None,
            "in_reply_to": comment.in_reply_to_id
        })
    
    # Get issue comments
    for comment in pr.get_issue_comments():
        result["issue_comments"].append({
            "author": comment.user.login,
            "body": comment.body,
            "created_at": comment.created_at.isoformat() if comment.created_at else None
        })
    
    return result


async def fetch_codeberg_pr(owner: str, repo: str, pr_number: int, pr_url: str) -> dict:
    """Fetch PR data from Codeberg (Gitea API)."""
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
        
        # Get review comments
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
        
        # Get issue comments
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


async def check_pr_reviews(pr_url: str) -> list[TextContent]:
    """Check PR for all reviews, change requests, and conversations."""
    try:
        platform, owner, repo, pr_number = parse_pr_url(pr_url)
        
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
                "REQUEST_CHANGES": "❌",  # Codeberg/Gitea naming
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
        
        return [
            TextContent(
                type="text",
                text=output
            )
        ]
        
    except Exception as e:
        return [TextContent(type="text", text=f"Error checking PR reviews: {str(e)}")]


async def get_pr_status(pr_url: str) -> list[TextContent]:
    """Get quick PR status summary."""
    try:
        platform, owner, repo, pr_number = parse_pr_url(pr_url)
        
        if platform == "github":
            result = await fetch_github_pr(owner, repo, pr_number, pr_url)
        else:  # codeberg
            result = await fetch_codeberg_pr(owner, repo, pr_number, pr_url)
        
        # Normalize state names between platforms
        change_requests = [r for r in result["reviews"] 
                          if r["state"] in ("CHANGES_REQUESTED", "REQUEST_CHANGES")]
        approvals = [r for r in result["reviews"] if r["state"] == "APPROVED"]
        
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


def main():
    """Run the MCP server."""
    import asyncio
    asyncio.run(mcp.server.stdio.stdio_server(server))


if __name__ == "__main__":
    main()
