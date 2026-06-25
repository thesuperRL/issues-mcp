#!/usr/bin/env python3
"""Show uncommitted local changes in browser."""

import asyncio
from pr_reviews_mcp.server import view_local_diff

async def main():
    result = await view_local_diff(
        repo_path=".",
        diff_type="uncommitted"
    )
    print(result[0].text)

if __name__ == "__main__":
    asyncio.run(main())
