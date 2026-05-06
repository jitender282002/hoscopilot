#!/usr/bin/env python3
"""
Simplified validation and cleanup script
Validates that files have basic observability structure and removes backups
"""

import sys
from pathlib import Path

def check_file_has_observability(file_path: Path) -> tuple[bool, str]:
    """Check if file has basic observability structure."""
    content = file_path.read_text()
    
    # Must have OpenTelemetry import
    has_otel = 'import opentelemetry.trace' in content or 'from opentelemetry import trace' in content
    
    # Must have tracer usage
    has_tracer = 'trace.get_tracer' in content or 'tracer = trace.get_tracer' in content
    
    # Must have span usage
    has_span = 'start_as_current_span' in content
    
    if not has_otel:
        return False, "Missing OpenTelemetry import"
    if not has_tracer:
        return False, "Missing tracer declaration/usage"
    if not has_span:
        return False, "Missing span usage"
    
    return True, "OK"


def main():
    base_dir = Path('/Users/mobcoderid-226/Documents/acuron/acuron.ai/be/acuron-be')
    
    # Find all backup files
    backup_files = list(base_dir.rglob('*.py.bak'))
    
    if not backup_files:
        print("✅ No backup files found")
        return 0
    
    print(f"\n🔍 Validating {len(backup_files)} files...\n")
    print("="*80)
    
    valid_count = 0
    invalid_files = []
    
    for backup_path in sorted(backup_files):
        original_path = backup_path.with_suffix('')  # Remove .bak
        
        if not original_path.exists():
            print(f"⚠️  Original file not found: {original_path.name}")
            continue
        
        is_valid, message = check_file_has_observability(original_path)
        
        if is_valid:
            valid_count += 1
            print(f"✅ {original_path.name}")
        else:
            invalid_files.append((original_path.name, message))
            print(f"❌ {original_path.name}: {message}")
    
    print("="*80)
    print("\n📊 Validation Summary:")
    print(f"   ✅ Valid: {valid_count}/{len(backup_files)}")
    print(f"   ❌ Invalid: {len(invalid_files)}/{len(backup_files)}")
    
    if invalid_files:
        print(f"\n⚠️  {len(invalid_files)} files need attention:")
        for filename, issue in invalid_files:
            print(f"   - {filename}: {issue}")
        print("\n   Please review these files before removing backups")
        return 1
    
    print(f"\n✅ All {len(backup_files)} files have observability!")
    
    # Ask for confirmation to delete backups
    print(f"\n🗑️  Ready to remove {len(backup_files)} backup files")
    response = input("   Delete all backup files? (yes/no): ")
    
    if response.lower() in ['yes', 'y']:
        deleted_count = 0
        for backup_path in backup_files:
            try:
                backup_path.unlink()
                deleted_count += 1
            except Exception as e:
                print(f"   ❌ Failed to delete {backup_path.name}: {e}")
        
        print(f"\n✅ Deleted {deleted_count} backup files")
        print("   Cleanup complete!")
    else:
        print("\n   Backup files retained")
    
    return 0


if __name__ == '__main__':
    sys.exit(main())
