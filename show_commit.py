#!/usr/bin/env python3
"""Show the latest commit diff in browser."""

import subprocess
import tempfile
import webbrowser
import re
from pr_reviews_mcp.server import generate_diff_html

# Get commit info
commit_info = subprocess.run(
    ["git", "log", "-1", "--pretty=format:%H%n%an%n%s"],
    capture_output=True,
    text=True,
    check=True
)
lines = commit_info.stdout.split('\n')
commit_sha_full = lines[0]
commit_sha = commit_sha_full[:7]
author = lines[1]
subject = lines[2]

# Get the diff
diff_result = subprocess.run(
    ["git", "show", "HEAD", "--format=", "--no-color"],
    capture_output=True,
    text=True,
    check=True
)
diff_text = diff_result.stdout

# Try to get remote URL and construct platform URL
platform_url = "#"
try:
    remote_result = subprocess.run(
        ["git", "config", "--get", "remote.origin.url"],
        capture_output=True,
        text=True,
        check=True
    )
    remote_url = remote_result.stdout.strip()
    
    # Parse GitHub URL
    if "github.com" in remote_url:
        # Handle both SSH and HTTPS formats
        match = re.search(r'github\.com[:/](.+?)(?:\.git)?$', remote_url)
        if match:
            repo_path = match.group(1)
            platform_url = f"https://github.com/{repo_path}/commit/{commit_sha_full}"
    
    # Parse Codeberg URL
    elif "codeberg.org" in remote_url:
        match = re.search(r'codeberg\.org[:/](.+?)(?:\.git)?$', remote_url)
        if match:
            repo_path = match.group(1)
            platform_url = f"https://codeberg.org/{repo_path}/commit/{commit_sha_full}"
except subprocess.CalledProcessError:
    pass  # No remote configured

# Generate title
title = f"Latest Commit: {subject}"

# Generate HTML
html_content = generate_diff_html(diff_text, title, platform_url)

# Save to temp file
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

print(f"✅ Opened diff viewer in browser")
print(f"\n**{title}**")
print(f"Author: {author}")
print(f"SHA: {commit_sha}")
print(f"File: {temp_path}")
print(f"\nThe commit diff is now displayed in your browser!")
