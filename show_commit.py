#!/usr/bin/env python3
"""Show the latest commit diff in browser."""

import subprocess
import tempfile
import webbrowser
from pr_reviews_mcp.server import generate_diff_html

# Get commit info
commit_info = subprocess.run(
    ["git", "log", "-1", "--pretty=format:%H%n%an%n%s"],
    capture_output=True,
    text=True,
    check=True
)
lines = commit_info.stdout.split('\n')
commit_sha = lines[0][:7]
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

# Generate title
title = f"Latest Commit: {subject}"
url_display = f"Commit {commit_sha} by {author}"

# Generate HTML
html_content = generate_diff_html(diff_text, title, url_display)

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
