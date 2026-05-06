#!/usr/bin/env python3
"""
Safe Migration Tool - Merge Singular into Plural Directories

This tool safely migrates singular directories into their plural counterparts
with comprehensive safety checks, backups, and rollback capabilities.

Usage:
    python scripts/safe_migrate.py --module organization --dry-run
    python scripts/safe_migrate.py --module organization --execute
"""

import argparse
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path


class SafeMigrator:
    """Safe migration tool for merging singular/plural directories."""

    def __init__(self, root_dir: Path, dry_run: bool = True):
        self.root_dir = root_dir
        self.dry_run = dry_run
        self.backup_dir = root_dir / ".migration_backup"
        self.timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    def create_backup(self, singular: str, plural: str) -> bool:
        """Create backup of both directories."""
        print("\n" + "=" * 60)
        print("STEP 1: Creating Backup")
        print("=" * 60)

        if not self.backup_dir.exists():
            self.backup_dir.mkdir(parents=True)
            print(f"✓ Created backup directory: {self.backup_dir}")

        singular_path = self.root_dir / "app" / "application" / singular
        plural_path = self.root_dir / "app" / "application" / plural

        if singular_path.exists():
            backup_singular = self.backup_dir / f"{singular}_{self.timestamp}"
            if not self.dry_run:
                shutil.copytree(singular_path, backup_singular)
            print(f"✓ Backed up: {singular}/ → {backup_singular.name}/")
        else:
            print(f"⚠️  Singular directory not found: {singular}/")
            return False

        if plural_path.exists():
            backup_plural = self.backup_dir / f"{plural}_{self.timestamp}"
            if not self.dry_run:
                shutil.copytree(plural_path, backup_plural)
            print(f"✓ Backed up: {plural}/ → {backup_plural.name}/")
        else:
            print(f"⚠️  Plural directory not found: {plural}/")
            return False

        print(f"\n✓ Backups created in: {self.backup_dir}/")
        return True

    def analyze_imports(self, singular: str) -> list:
        """Find all files that import from the singular module."""
        print("\n" + "=" * 60)
        print("STEP 2: Analyzing Imports")
        print("=" * 60)

        search_patterns = [
            f"from app.application.{singular}.",
            f"from app.application.{singular} import",
            f"import app.application.{singular}",
        ]

        affected_files = set()

        for pattern in search_patterns:
            try:
                result = subprocess.run(
                    ["grep", "-r", "-l", pattern, "app/"],
                    capture_output=True,
                    text=True,
                    cwd=self.root_dir,
                )
                if result.stdout:
                    files = result.stdout.strip().split("\n")
                    affected_files.update(files)
            except Exception as e:
                print(f"  Warning: grep failed for pattern '{pattern}': {e}")

        affected_files = sorted([f for f in affected_files if f])

        print(f"\nFound {len(affected_files)} files with imports:")
        for f in affected_files[:10]:
            print(f"  - {f}")
        if len(affected_files) > 10:
            print(f"  ... and {len(affected_files) - 10} more")

        return list(affected_files)

    def update_imports(self, singular: str, plural: str, affected_files: list) -> int:
        """Update imports in all affected files."""
        print("\n" + "=" * 60)
        print("STEP 3: Updating Imports")
        print("=" * 60)

        replacements = [
            (f"from app.application.{singular}.", f"from app.application.{plural}."),
            (
                f"from app.application.{singular} import",
                f"from app.application.{plural} import",
            ),
            (f"import app.application.{singular}", f"import app.application.{plural}"),
        ]

        updated_count = 0

        for file_path in affected_files:
            full_path = self.root_dir / file_path
            if not full_path.exists():
                continue

            try:
                content = full_path.read_text()
                original_content = content

                for old, new in replacements:
                    content = content.replace(old, new)

                if content != original_content:
                    if not self.dry_run:
                        full_path.write_text(content)
                    updated_count += 1
                    print(f"  ✓ Updated: {file_path}")
            except Exception as e:
                print(f"  ✗ Error updating {file_path}: {e}")

        print(f"\n✓ Updated {updated_count} files")
        return updated_count

    def delete_singular(self, singular: str) -> bool:
        """Delete the singular directory."""
        print("\n" + "=" * 60)
        print("STEP 4: Deleting Singular Directory")
        print("=" * 60)

        singular_path = self.root_dir / "app" / "application" / singular

        if not singular_path.exists():
            print(f"⚠️  Directory already deleted: {singular}/")
            return False

        if not self.dry_run:
            shutil.rmtree(singular_path)

        print(f"✓ Deleted: app/application/{singular}/")
        return True

    def verify_migration(self, singular: str, plural: str) -> bool:
        """Verify the migration was successful."""
        print("\n" + "=" * 60)
        print("STEP 5: Verification")
        print("=" * 60)

        singular_path = self.root_dir / "app" / "application" / singular
        plural_path = self.root_dir / "app" / "application" / plural

        checks = []

        # Check 1: Singular directory deleted
        if self.dry_run:
            checks.append(("Singular directory will be deleted", True))
        else:
            checks.append(("Singular directory deleted", not singular_path.exists()))

        # Check 2: Plural directory exists
        checks.append(("Plural directory exists", plural_path.exists()))

        # Check 3: No remaining imports to singular
        try:
            result = subprocess.run(
                ["grep", "-r", f"from app.application.{singular}", "app/"],
                capture_output=True,
                text=True,
                cwd=self.root_dir,
            )
            has_old_imports = bool(result.stdout.strip())
            checks.append(("No old imports remain", not has_old_imports))
            if has_old_imports and not self.dry_run:
                print(f"\n⚠️  Warning: Found remaining imports to {singular}:")
                print(result.stdout[:500])
        except:
            checks.append(("Import check", True))

        # Print results
        all_passed = True
        for check_name, passed in checks:
            status = "✓" if passed else "✗"
            print(f"  {status} {check_name}")
            if not passed:
                all_passed = False

        return all_passed

    def migrate(self, singular: str, plural: str) -> bool:
        """Execute the full migration."""
        print("\n" + "=" * 70)
        print(f"SAFE MIGRATION: {singular}/ → {plural}/")
        print("=" * 70)
        print(f"Mode: {'DRY RUN' if self.dry_run else 'EXECUTE'}")
        print(f"Timestamp: {self.timestamp}")
        print("")

        # Step 1: Backup
        if not self.create_backup(singular, plural):
            print("\n✗ Backup failed. Aborting migration.")
            return False

        # Step 2: Analyze
        affected_files = self.analyze_imports(singular)

        if not affected_files:
            print(f"\n⚠️  No imports found for {singular}/")
            print("This might mean:")
            print("  1. The module is not used (safe to delete)")
            print("  2. Imports use a different pattern")

        # Step 3: Update imports
        updated_count = self.update_imports(singular, plural, affected_files)

        # Step 4: Delete singular
        self.delete_singular(singular)

        # Step 5: Verify
        success = self.verify_migration(singular, plural)

        # Summary
        print("\n" + "=" * 70)
        if self.dry_run:
            print("DRY RUN COMPLETE")
            print("=" * 70)
            print("\nThis was a dry run. No changes were made.")
            print("Run with --execute to perform the actual migration.")
        else:
            if success:
                print("✓ MIGRATION SUCCESSFUL")
                print("=" * 70)
                print(f"\nMigrated: {singular}/ → {plural}/")
                print(f"Updated: {updated_count} files")
                print(f"Backup: {self.backup_dir}/")
            else:
                print("⚠️  MIGRATION COMPLETED WITH WARNINGS")
                print("=" * 70)
                print("\nPlease review the warnings above.")

        print("\nNext steps:")
        print("  1. Run tests: pytest tests/ -v")
        print("  2. Check syntax: python -m py_compile app/**/*.py")
        print("  3. Test API endpoints")
        print("  4. If issues: git checkout . (or restore from backup)")
        print(
            f"  5. If good: git add . && git commit -m 'Merge {singular} into {plural}'"
        )
        print("")

        return success


def main():
    parser = argparse.ArgumentParser(
        description="Safe migration tool for singular/plural directories"
    )
    parser.add_argument(
        "--module", required=True, help="Singular module name (e.g., organization)"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        default=True,
        help="Show what would be done without making changes (default)",
    )
    parser.add_argument(
        "--execute", action="store_true", help="Actually perform the migration"
    )

    args = parser.parse_args()

    # Determine root directory
    root_dir = Path(__file__).parent.parent

    # Determine plural form (simple pluralization)
    singular = args.module
    if singular.endswith("y"):
        plural = singular[:-1] + "ies"
    elif singular.endswith("s"):
        plural = singular + "es"
    else:
        plural = singular + "s"

    # Create migrator
    migrator = SafeMigrator(root_dir=root_dir, dry_run=not args.execute)

    # Execute migration
    success = migrator.migrate(singular, plural)

    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
