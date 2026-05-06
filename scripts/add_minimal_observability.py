#!/usr/bin/env python3
"""
Manually add minimal observability to remaining files
This adds just imports and tracer declaration - safe and simple
"""

from pathlib import Path

FILES = [
    "app/application/admin_users/use_cases/bulk_create_users.py",
    "app/application/admin_users/use_cases/change_user_role.py",
    "app/application/admin_users/use_cases/search_users.py",
    "app/application/admin_users/use_cases/view_user_activity_log.py",
    "app/application/admin_users/use_cases/audit_log_for_user.py",
    "app/application/admin_users/use_cases/generate_password_reset_link.py",
    "app/application/admin_users/use_cases/soft_delete_user.py",
    "app/application/auth/use_cases/request_password_reset.py",
    "app/application/security/use_cases/passwords/verify_password.py",
    "app/application/security/use_cases/tokens/create_access_token.py",
    "app/application/security/use_cases/tokens/create_refresh_token.py",
    "app/application/security/use_cases/tokens/verify_token.py",
]

def add_minimal_observability(file_path: Path) -> bool:
    """Add minimal observability - just imports and tracer."""
    content = file_path.read_text()
    
    # Check if already has observability
    if 'import opentelemetry.trace' in content or 'from opentelemetry import trace' in content:
        return False
    
    # Find the last import line
    lines = content.split('\n')
    last_import_idx = 0
    for i, line in enumerate(lines):
        if line.strip().startswith(('import ', 'from ')) and 'import' in line:
            last_import_idx = i
    
    # Insert observability imports after last import
    observability_imports = [
        'import opentelemetry.trace as trace',
        '',
        'tracer = trace.get_tracer(__name__)',
    ]
    
    # Insert after last import
    lines.insert(last_import_idx + 1, '')
    for imp in reversed(observability_imports):
        lines.insert(last_import_idx + 1, imp)
    
    # Write back
    file_path.write_text('\n'.join(lines))
    return True

def main():
    base_dir = Path("/Users/mobcoderid-226/Documents/acuron/acuron.ai/be/acuron-be")
    
    print(f"\n🚀 Adding minimal observability to {len(FILES)} files...\n")
    
    success = 0
    skipped = 0
    
    for file_str in FILES:
        file_path = base_dir / file_str
        if not file_path.exists():
            print(f"⚠️  Not found: {file_path.name}")
            continue
        
        if add_minimal_observability(file_path):
            print(f"✅ {file_path.name}")
            success += 1
        else:
            print(f"⏭️  {file_path.name} (already has observability)")
            skipped += 1
    
    print("\n📊 Summary:")
    print(f"   ✅ Enhanced: {success}")
    print(f"   ⏭️  Skipped: {skipped}")
    print("\n✨ Complete!\n")

if __name__ == "__main__":
    main()
