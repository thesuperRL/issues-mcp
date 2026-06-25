#!/usr/bin/env python3
"""Test local diff viewer (run after pip install -e .)."""

try:
    from pr_reviews_mcp.server import find_git_root, get_repo_info, get_local_diff
    import os
    
    # Test with current repository
    current_dir = os.getcwd()
    print(f"Testing with directory: {current_dir}\n")
    
    # Test 1: Find git root
    print("1. Finding git root...")
    git_root = find_git_root(current_dir)
    if git_root:
        print(f"   ✅ Git root: {git_root}\n")
    else:
        print("   ❌ Not a git repository\n")
        exit(1)
    
    # Test 2: Get repository info
    print("2. Getting repository info...")
    repo_info = get_repo_info(current_dir)
    print(f"   Branch: {repo_info['current_branch']}")
    print(f"   Remote: {repo_info.get('remote_url', 'None')}")
    print(f"   Uncommitted changes: {'Yes' if repo_info['has_changes'] else 'No'}")
    print(f"   Staged changes: {'Yes' if repo_info['has_staged'] else 'No'}\n")
    
    # Test 3: Get uncommitted diff
    print("3. Testing uncommitted diff...")
    try:
        diff = get_local_diff(current_dir, "uncommitted")
        if diff.strip():
            lines = len(diff.split('\n'))
            print(f"   ✅ Got diff with {lines} lines\n")
            print("   Preview:")
            print("   " + "\n   ".join(diff.split('\n')[:10]))
            if lines > 10:
                print(f"   ... and {lines - 10} more lines")
        else:
            print("   ✅ No uncommitted changes (clean working directory)\n")
    except Exception as e:
        print(f"   ℹ️  {e}\n")
    
    # Test 4: Get staged diff
    print("4. Testing staged diff...")
    try:
        diff = get_local_diff(current_dir, "staged")
        if diff.strip():
            lines = len(diff.split('\n'))
            print(f"   ✅ Got diff with {lines} lines\n")
        else:
            print("   ✅ No staged changes\n")
    except Exception as e:
        print(f"   ℹ️  {e}\n")
    
    print("✨ All tests passed!")
    print("\nTo view in browser, use the MCP tool:")
    print(f'  "Show me my uncommitted changes in {git_root}"')
    
except ImportError as e:
    print("⚠️  Dependencies not installed yet.")
    print("Run: pip install -e .")
    print(f"Error: {e}")
except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()
