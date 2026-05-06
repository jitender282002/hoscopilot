#!/usr/bin/env python3
"""
Batch add observability to specific files
This script adds observability to the remaining admin_users files
"""

import sys
from pathlib import Path

# Add the parent directory to the path
sys.path.insert(0, str(Path(__file__).parent))

from add_observability import ObservabilityEnhancer

# Files to process
FILES_TO_PROCESS = [
    "app/application/admin_users/use_cases/request_password_reset.py",
    "app/application/admin_users/use_cases/generate_password_reset_link.py",
    "app/application/admin_users/use_cases/login.py",
    "app/application/admin_users/use_cases/get_user_by_id.py",
    "app/application/admin_users/use_cases/search_users.py",
    "app/application/admin_users/use_cases/update_user_profile.py",
    "app/application/admin_users/use_cases/change_user_role.py",
    "app/application/admin_users/use_cases/soft_delete_user.py",
    "app/application/admin_users/use_cases/bulk_create_users.py",
    "app/application/admin_users/use_cases/audit_log_for_user.py",
    "app/application/admin_users/use_cases/view_user_activity_log.py",
]

def main():
    base_dir = Path("/Users/mobcoderid-226/Documents/acuron/acuron.ai/be/acuron-be")
    
    print(f"\\n🚀 Batch Processing {len(FILES_TO_PROCESS)} files...\\n")
    
    success_count = 0
    skip_count = 0
    error_count = 0
    
    for file_path_str in FILES_TO_PROCESS:
        file_path = base_dir / file_path_str
        
        try:
            if not file_path.exists():
                print(f"⚠️  Skipping {file_path.name} - File not found")
                skip_count += 1
                continue
            
            enhancer = ObservabilityEnhancer(file_path)
            
            if enhancer.has_observability():
                print(f"⏭️  Skipping {file_path.name} - Already has observability")
                skip_count += 1
                continue
            
            enhancer.save(backup=True)
            success_count += 1
            
        except Exception as e:
            print(f"❌ Error processing {file_path.name}: {e}")
            error_count += 1
    
    print("\\n📊 Summary:")
    print(f"   ✅ Successfully processed: {success_count}")
    print(f"   ⏭️  Skipped: {skip_count}")
    print(f"   ❌ Errors: {error_count}")
    print("\\n✨ Batch processing complete!\\n")

if __name__ == "__main__":
    main()
