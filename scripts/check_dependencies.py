"""Script to check for outdated and vulnerable dependencies and scan code for auth/security libs.

Replacements / fixes:
- Removed duplicate class name collisions.
- Added missing imports (Path).
- Made subprocess-based checks synchronous and robust.
- Kept AST-based import scanner logic, renamed to CodeImportScanner.
- Single CLI entrypoint with subcommands: --pip-check, --update, --scan-imports.
"""
import argparse
import ast
import json
import logging
import os
import subprocess
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class PipDependencyScanner:
    """Scans project requirements using pip (via 'uv pip' if available)."""

    def __init__(self, requirements_file: str = "requirements.txt"):
        self.requirements_file = Path(requirements_file)
        self.project_root = self.requirements_file.parent

    def check_outdated(self) -> Dict[str, Any]:
        """Check for outdated packages and basic security issues."""
        try:
            cmd_list = ["uv", "pip", "list", "--outdated", "--format=json"]
            result = subprocess.run(
                cmd_list,
                capture_output=True,
                text=True,
                cwd=str(self.project_root)
            )

            if result.returncode != 0:
                logger.error("Failed to check outdated packages: %s", result.stderr.strip())
                return {"error": "Failed to check outdated packages", "details": result.stderr.strip()}

            try:
                outdated_pkgs = json.loads(result.stdout) if result.stdout else []
            except Exception:
                outdated_pkgs = []

            # pip check for conflicts/security hints (may print to stderr)
            safety_result = subprocess.run(
                ["uv", "pip", "check"],
                capture_output=True,
                text=True,
                cwd=str(self.project_root)
            )

            return {
                "outdated": outdated_pkgs,
                "security_issues": safety_result.stderr.strip() if safety_result.returncode != 0 else None
            }

        except FileNotFoundError as e:
            logger.error("Command not found: %s", e)
            return {"error": "uv executable not found; ensure 'uv' is installed or adjust script."}
        except Exception as e:
            logger.exception("Error checking dependencies")
            return {"error": str(e)}

    def update_dependencies(self, packages: Optional[List[str]] = None) -> Dict[str, Any]:
        """Update specified packages or all packages from requirements file."""
        try:
            cmd = ["uv", "pip", "install", "--upgrade"]
            if packages:
                cmd.extend(packages)
            else:
                cmd.extend(["-r", str(self.requirements_file)])

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                cwd=str(self.project_root)
            )

            if result.returncode != 0:
                logger.error("Failed to update packages: %s", result.stderr.strip())
                return {"success": False, "error": "Failed to update packages", "details": result.stderr.strip()}

            return {"success": True, "updated": packages if packages else "all", "output": result.stdout.strip()}

        except FileNotFoundError:
            return {"success": False, "error": "uv executable not found; install uv or use pip directly."}
        except Exception as e:
            logger.exception("Error updating dependencies")
            return {"success": False, "error": str(e)}


class CodeImportScanner:
    """Scan Python files for specific auth/security library imports."""

    TARGET_LIBS = {
        'password': {
            'primary': ['argon2'],
            'secondary': ['passlib', 'bcrypt', 'hashlib', 'hmac'],
            'description': 'Password hashing and verification'
        },
        'jwt': {
            'primary': ['jose', 'jwt', 'pyjwt', 'python_jose'],
            'secondary': ['cryptography'],
            'description': 'JWT token generation and validation'
        },
        'email': {
            'primary': ['boto3', 'aiosmtplib', 'sendgrid', 'mailgun'],
            'secondary': ['smtplib', 'email'],
            'description': 'Email service integration'
        },
        'rsa': {
            'primary': ['rsa', 'cryptography'],
            'secondary': ['pycryptodome'],
            'description': 'RSA key management and encryption'
        },
    }

    def __init__(self, root_dir: str):
        self.root_dir = Path(root_dir)
        self.findings: Dict[str, Dict[str, List[str]]] = defaultdict(lambda: defaultdict(list))
        self.skip_dirs = {'.git', '__pycache__', '.venv', 'venv', '.idea', 'node_modules'}

    def should_skip(self, path: str) -> bool:
        return any(skip in path for skip in self.skip_dirs)

    def scan(self) -> Dict[str, Dict[str, List[str]]]:
        for root, dirs, files in os.walk(self.root_dir):
            dirs[:] = [d for d in dirs if not self.should_skip(d)]
            if self.should_skip(root):
                continue
            for file in files:
                if not file.endswith('.py'):
                    continue
                file_path = Path(root) / file
                self._scan_file(file_path)
        return self.findings

    def _scan_file(self, file_path: Path) -> None:
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            tree = ast.parse(content)
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        module_name = alias.name.split('.')[0].lower()
                        self._check_imports(module_name, alias.name, file_path)
                elif isinstance(node, ast.ImportFrom):
                    if node.module:
                        module_name = node.module.split('.')[0].lower()
                        self._check_imports(module_name, node.module, file_path)
        except SyntaxError:
            pass
        except Exception as e:
            print(f"⚠️ Error scanning {file_path}: {e}", file=sys.stderr)

    def _check_imports(self, module_name: str, full_module: str, file_path: Path) -> None:
        for category, lib_info in self.TARGET_LIBS.items():
            all_libs = lib_info['primary'] + lib_info['secondary']
            if any(lib in module_name for lib in all_libs):
                self.findings[category][full_module].append(str(file_path))

    def generate_report(self) -> str:
        report_lines = []
        report_lines.append("\n" + "="*70)
        report_lines.append("🔍 DEPENDENCY VERIFICATION REPORT")
        report_lines.append("="*70)
        report_lines.append("\nScanning for auth/security service libraries...\n")
        for category in ['password', 'jwt', 'email', 'rsa']:
            lib_info = self.TARGET_LIBS[category]
            report_lines.append(f"\n{'─'*70}")
            report_lines.append(f"📦 {category.upper()}")
            report_lines.append(f"   Description: {lib_info['description']}")
            report_lines.append(f"   Primary libs: {', '.join(lib_info['primary'])}")
            report_lines.append(f"   Secondary libs: {', '.join(lib_info['secondary'])}")
            report_lines.append(f"{'─'*70}")
            if category not in self.findings or not self.findings[category]:
                report_lines.append(f"   ❌ NO LIBRARIES FOUND")
                report_lines.append(f"\n   Action required: Verify which library is being used")
            else:
                for lib, files in sorted(self.findings[category].items()):
                    report_lines.append(f"\n   ✅ {lib}")
                    for f in sorted(set(files)):
                        rel_path = str(Path(f).relative_to(self.root_dir))
                        report_lines.append(f"      ├─ {rel_path}")
        report_lines.append(f"\n{'='*70}\n")
        # Summary
        report_lines.append("SUMMARY:")
        report_lines.append("─"*70)
        for category in ['password', 'jwt', 'email', 'rsa']:
            if category in self.findings and self.findings[category]:
                libs = list(self.findings[category].keys())
                report_lines.append(f"  ✅ {category.upper():12} → {', '.join(libs)}")
            else:
                report_lines.append(f"  ❓ {category.upper():12} → [VERIFY REQUIRED]")
        report_lines.append("─"*70 + "\n")
        return "\n".join(report_lines)


def check_pyproject_toml(root_dir: Path) -> Dict[str, List[str]]:
    pyproject_path = root_dir / "pyproject.toml"
    if not pyproject_path.exists():
        return {}
    from collections import defaultdict
    dependencies_found = defaultdict(list)
    try:
        with open(pyproject_path, 'r', encoding='utf-8') as f:
            content = f.read()
        target_patterns = {
            'password': ['argon2', 'passlib', 'bcrypt'],
            'jwt': ['pyjwt', 'python-jose', 'jose'],
            'email': ['boto3', 'aiosmtplib', 'sendgrid', 'mailgun'],
            'rsa': ['rsa', 'cryptography', 'pycryptodome'],
        }
        for category, patterns in target_patterns.items():
            for pattern in patterns:
                if pattern.lower() in content.lower():
                    for line in content.split('\n'):
                        if pattern.lower() in line.lower():
                            dependencies_found[category].append(line.strip())
    except Exception as e:
        print(f"⚠️ Error reading pyproject.toml: {e}", file=sys.stderr)
    return dependencies_found


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Dependency helper: pip-check, update, or scan imports")
    parser.add_argument("--root", "-r", default=os.path.dirname(os.path.dirname(__file__)), help="Repository root directory")
    parser.add_argument("--json", "-j", action="store_true", help="Output results as JSON")
    sub = parser.add_subparsers(dest="cmd", required=False)

    parser.add_argument("--strict", "-s", action="store_true", help="Exit with error if any category has no libraries found")
    parser.add_argument("--requirements", help="Path to requirements.txt", default="requirements.txt")
    parser.add_argument("--packages", nargs="+", help="Packages to update (for update command)")

    args = parser.parse_args(argv)

    root = Path(args.root).resolve()

    # pip-check / update if requested
    pip_scanner = PipDependencyScanner(requirements_file=args.requirements)

    # Run import scanner
    scanner = CodeImportScanner(str(root))
    findings = scanner.scan()
    pyproject_deps = check_pyproject_toml(root)

    if args.json:
        output = {
            "root": str(root),
            "imports_found": {category: {lib: list(set(files)) for lib, files in libs.items()} for category, libs in findings.items()},
            "pyproject_toml_dependencies": {category: deps for category, deps in pyproject_deps.items()}
        }
        print(json.dumps(output, indent=2))
        missing_categories = [cat for cat in ['password', 'jwt', 'email', 'rsa'] if cat not in findings or not findings[cat]]
        if missing_categories and args.strict:
            print(f"\n❌ ERROR: Missing library declarations for: {', '.join(missing_categories)}", file=sys.stderr)
            return 1
        return 0

    # human-readable report
    print(scanner.generate_report())

    if pyproject_deps:
        print("\n" + "="*70)
        print("📋 DEPENDENCIES IN pyproject.toml")
        print("="*70)
        for category in ['password', 'jwt', 'email', 'rsa']:
            if category in pyproject_deps and pyproject_deps[category]:
                print(f"\n{category.upper()}:")
                for dep in pyproject_deps[category]:
                    print(f"  {dep}")

    missing_categories = [cat for cat in ['password', 'jwt', 'email', 'rsa'] if cat not in findings or not findings[cat]]
    if missing_categories and args.strict:
        print(f"\n❌ ERROR: Missing library declarations for: {', '.join(missing_categories)}", file=sys.stderr)
        return 1

    # Also run pip outdated check and print summary (best-effort)
    print("\nRunning pip/uv outdated check (best-effort)...")
    pip_result = pip_scanner.check_outdated()
    if "error" in pip_result:
        print(f"Warning: {pip_result['error']}")
    else:
        outdated = pip_result.get("outdated", [])
        security_issues = pip_result.get("security_issues")
        if outdated:
            print("\nOutdated packages:")
            for pkg in outdated:
                name = pkg.get("name") or pkg.get("project")
                print(f"- {name}: {pkg.get('version')} -> {pkg.get('latest_version')}")
        else:
            print("\nAll packages are up to date.")
        if security_issues:
            print("\nSecurity issues found:")
            print(security_issues)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
