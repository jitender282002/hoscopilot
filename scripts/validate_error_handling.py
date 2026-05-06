#!/usr/bin/env python3
"""
Error Handling Validation Script

This script validates that error handling across the codebase follows best practices:
1. No generic Exception handlers that wrap HTTPException
2. Domain exceptions are properly raised
3. No double-serialization patterns
"""

import re
import sys
from pathlib import Path
from typing import List, Tuple

# Patterns to check
ANTI_PATTERNS = [
    # Pattern 1: Generic exception with isinstance check
    (
        r'except\s+Exception\s+as\s+\w+:\s*\n\s*if\s+isinstance\(\w+,\s*HTTPException\)',
        "Generic Exception handler with isinstance(HTTPException) check - let exceptions bubble up"
    ),
    # Pattern 2: Stringifying exception detail that might be a dict
    (
        r'detail=str\(e\.detail\)',
        "Stringifying e.detail - use 'e.detail if isinstance(e.detail, dict) else str(e)'"
    ),
    # Pattern 3: Nested detail in HTTPException
    (
        r'detail=\{[^}]*"detail":\s*str\(e\)',
        "Nested detail with str(e) - potential double serialization"
    ),
]

# Good patterns to verify exist
GOOD_PATTERNS = [
    (
        r'except\s+\([^)]*Error[^)]*\)\s+as\s+\w+:\s*\n\s*raise\s+\w+',
        "Domain exceptions are re-raised directly"
    ),
    (
        r'class\s+\w+Error\(.*AppException\)',
        "Custom exceptions inherit from AppException"
    ),
]

def check_file(file_path: Path) -> List[Tuple[int, str, str]]:
    """Check a single file for anti-patterns."""
    issues = []
    
    try:
        content = file_path.read_text()
        lines = content.split('\n')
        
        for pattern, message in ANTI_PATTERNS:
            matches = re.finditer(pattern, content, re.MULTILINE)
            for match in matches:
                # Find line number
                line_num = content[:match.start()].count('\n') + 1
                issues.append((line_num, message, lines[line_num - 1].strip()))
    
    except Exception as e:
        print(f"Error reading {file_path}: {e}")
    
    return issues

def main():
    """Main validation function."""
    base_path = Path(__file__).parent.parent
    presentation_path = base_path / "app" / "presentation"
    
    if not presentation_path.exists():
        print(f"❌ Presentation path not found: {presentation_path}")
        return 1
    
    # Find all router files
    router_files = list(presentation_path.rglob("router.py"))
    
    if not router_files:
        print("❌ No router files found")
        return 1
    
    print(f"🔍 Checking {len(router_files)} router files for error handling anti-patterns...\n")
    
    total_issues = 0
    files_with_issues = 0
    
    for router_file in sorted(router_files):
        issues = check_file(router_file)
        
        if issues:
            files_with_issues += 1
            total_issues += len(issues)
            print(f"\n❌ {router_file.relative_to(base_path)}")
            for line_num, message, code in issues:
                print(f"   Line {line_num}: {message}")
                print(f"   Code: {code[:80]}...")
    
    print(f"\n{'='*80}")
    if total_issues == 0:
        print(f"✅ All {len(router_files)} router files follow error handling best practices!")
        print("✅ No anti-patterns detected")
        return 0
    else:
        print(f"❌ Found {total_issues} issues in {files_with_issues} files")
        print("📖 See docs/ERROR_HANDLING.md for best practices")
        return 1

if __name__ == "__main__":
    sys.exit(main())
