#!/usr/bin/env python3
"""Quick test to verify platform detection (run after pip install -e .)."""

try:
    from pr_reviews_mcp.server import detect_platform, parse_pr_url
    
    # Test URLs
    test_cases = [
        ("https://github.com/owner/repo/pull/123", "github", "owner", "repo", 123),
        ("https://codeberg.org/owner/repo/pulls/456", "codeberg", "owner", "repo", 456),
    ]
    
    print("Testing platform detection and URL parsing...\n")
    
    for url, expected_platform, expected_owner, expected_repo, expected_number in test_cases:
        try:
            platform, owner, repo, pr_number = parse_pr_url(url)
            
            status = "✅" if (
                platform == expected_platform and
                owner == expected_owner and
                repo == expected_repo and
                pr_number == expected_number
            ) else "❌"
            
            print(f"{status} {url}")
            print(f"   Platform: {platform}, Owner: {owner}, Repo: {repo}, PR: {pr_number}")
            
        except Exception as e:
            print(f"❌ {url}")
            print(f"   Error: {e}")
        
        print()
    
    print("Done!")
    
except ImportError:
    print("⚠️  Dependencies not installed yet.")
    print("Run: pip install -e .")
    print("Then try again.")
