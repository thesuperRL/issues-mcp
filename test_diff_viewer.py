#!/usr/bin/env python3
"""Test the diff viewer with a sample diff (run after pip install -e .)."""

try:
    from pr_reviews_mcp.server import generate_diff_html
    import tempfile
    import webbrowser
    
    # Sample diff
    sample_diff = """diff --git a/src/main.py b/src/main.py
index 1234567..abcdefg 100644
--- a/src/main.py
+++ b/src/main.py
@@ -1,10 +1,12 @@
 def hello_world():
-    print("Hello, World!")
+    print("Hello, Universe!")
+    print("This is a new line")
 
 def main():
+    # Added a comment
     hello_world()
-    print("Goodbye")
+    print("See you later!")
 
 if __name__ == "__main__":
     main()
diff --git a/README.md b/README.md
index 9876543..fedcba9 100644
--- a/README.md
+++ b/README.md
@@ -1,5 +1,6 @@
 # My Project
 
-This is a test project.
+This is an awesome test project.
+With more documentation!
 
 ## Usage"""
    
    print("Generating sample diff HTML...")
    html = generate_diff_html(
        sample_diff,
        "Test Diff Viewer",
        "https://github.com/test/repo/pull/1"
    )
    
    # Save to temp file
    with tempfile.NamedTemporaryFile(mode='w', suffix='.html', delete=False, encoding='utf-8') as f:
        f.write(html)
        temp_path = f.name
    
    print(f"✅ Generated: {temp_path}")
    print("🌐 Opening in browser...")
    
    webbrowser.open(f'file://{temp_path}')
    
    print("✨ Done! Check your browser.")
    print("\nThe diff viewer shows:")
    print("  • GitHub-style dark theme")
    print("  • Color-coded additions (green) and deletions (red)")
    print("  • File-by-file view")
    print("  • Hunk headers with line numbers")
    
except ImportError as e:
    print("⚠️  Dependencies not installed yet.")
    print("Run: pip install -e .")
    print(f"Error: {e}")
except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()
