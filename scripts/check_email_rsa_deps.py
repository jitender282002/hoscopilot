"""
Specialized dependency checker for Email and RSA services.
Checks:
  - Email: boto3, aiosmtplib, sendgrid, mailgun, smtplib
  - RSA: cryptography, rsa, pycryptodome
"""
import ast
import os
import sys
from pathlib import Path
from typing import Dict, List, Tuple

class EmailRSAChecker:
    """Check email and RSA library usage in the codebase."""
    
    TARGET_FILES = {
        'email': [
            'app/infrastructure/email/',
            'app/application/org_users/use_cases/invite',
            'app/application/org_users/use_cases/request_password_reset',
        ],
        'rsa': [
            'app/core/security/rsa_keys.py',
            'app/core/security/jwt_rsa.py',
            'app/core/lifespan/rsa_loader.py',
            'app/core/lifespan/jwks_loader.py',
        ]
    }
    
    LIBRARIES = {
        'email': {
            'boto3': 'AWS SES (Simple Email Service)',
            'aiosmtplib': 'Async SMTP for email sending',
            'sendgrid': 'SendGrid API for email',
            'mailgun': 'Mailgun API for email',
            'smtplib': 'Standard Python SMTP',
            'email': 'Standard Python email module',
        },
        'rsa': {
            'cryptography': 'Modern cryptography library (recommended)',
            'rsa': 'Pure Python RSA library',
            'pycryptodome': 'PyCryptodome fork (Crypto module)',
            'jwt': 'JWT handling (may include RSA)',
        }
    }
    
    def __init__(self, root_dir: str):
        self.root_dir = Path(root_dir)
        self.email_findings: Dict[str, List[Tuple[str, str]]] = {}
        self.rsa_findings: Dict[str, List[Tuple[str, str]]] = {}
    
    def scan_email(self) -> Dict[str, List[Tuple[str, str]]]:
        """Scan email-related files for library usage."""
        print("\n🔍 Scanning EMAIL service files...")
        print("─" * 70)
        
        self.email_findings = self._scan_category(
            'email',
            self.TARGET_FILES['email'],
            self.LIBRARIES['email'].keys()
        )
        
        return self.email_findings
    
    def scan_rsa(self) -> Dict[str, List[Tuple[str, str]]]:
        """Scan RSA-related files for library usage."""
        print("\n🔍 Scanning RSA service files...")
        print("─" * 70)
        
        self.rsa_findings = self._scan_category(
            'rsa',
            self.TARGET_FILES['rsa'],
            self.LIBRARIES['rsa'].keys()
        )
        
        return self.rsa_findings
    
    def _scan_category(
        self,
        category: str,
        target_paths: List[str],
        libraries: List[str]
    ) -> Dict[str, List[Tuple[str, str]]]:
        """Scan specific category files for library imports."""
        findings: Dict[str, List[Tuple[str, str]]] = {lib: [] for lib in libraries}
        
        for target_path in target_paths:
            full_path = self.root_dir / target_path
            
            if full_path.is_file():
                self._scan_file(full_path, findings, libraries)
            elif full_path.is_dir():
                for py_file in full_path.rglob('*.py'):
                    self._scan_file(py_file, findings, libraries)
        
        return findings
    
    def _scan_file(
        self,
        file_path: Path,
        findings: Dict[str, List[Tuple[str, str]]],
        libraries: List[str]
    ) -> None:
        """Scan a single file for imports."""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            tree = ast.parse(content)
            
            for node in ast.walk(tree):
                # Direct imports: import module
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        module_name = alias.name.split('.')[0].lower()
                        for lib in libraries:
                            if lib.lower() in module_name:
                                rel_path = str(file_path.relative_to(self.root_dir))
                                findings[lib].append((rel_path, alias.name))
                
                # From imports: from module import ...
                elif isinstance(node, ast.ImportFrom):
                    if node.module:
                        module_name = node.module.split('.')[0].lower()
                        for lib in libraries:
                            if lib.lower() in module_name:
                                rel_path = str(file_path.relative_to(self.root_dir))
                                findings[lib].append((rel_path, node.module))
        
        except SyntaxError:
            pass
        except Exception as e:
            print(f"⚠️ Error scanning {file_path}: {e}", file=sys.stderr)
    
    def generate_email_report(self) -> str:
        """Generate email service report."""
        lines = []
        lines.append("\n" + "=" * 70)
        lines.append("📧 EMAIL SERVICE VERIFICATION")
        lines.append("=" * 70)
        
        if not self.email_findings:
            lines.append("\n❌ No email libraries found in scan results!")
            return "\n".join(lines)
        
        found_any = False
        for lib, occurrences in self.email_findings.items():
            if occurrences:
                found_any = True
                description = self.LIBRARIES['email'].get(lib, 'Unknown')
                lines.append(f"\n✅ {lib.upper()}")
                lines.append(f"   Description: {description}")
                lines.append(f"   Locations:")
                for file_path, import_stmt in occurrences:
                    lines.append(f"     ├─ {file_path}")
                    lines.append(f"        → {import_stmt}")
        
        if not found_any:
            lines.append("\n⚠️ No standard email libraries detected!")
            lines.append("\nPossible reasons:")
            lines.append("  1. Email service implemented with custom code")
            lines.append("  2. Email service located outside target files")
            lines.append("  3. Using email via dependency injection (no direct imports)")
        
        return "\n".join(lines)
    
    def generate_rsa_report(self) -> str:
        """Generate RSA service report."""
        lines = []
        lines.append("\n" + "=" * 70)
        lines.append("🔐 RSA SERVICE VERIFICATION")
        lines.append("=" * 70)
        
        if not self.rsa_findings:
            lines.append("\n❌ No RSA libraries found in scan results!")
            return "\n".join(lines)
        
        found_any = False
        for lib, occurrences in self.rsa_findings.items():
            if occurrences:
                found_any = True
                description = self.LIBRARIES['rsa'].get(lib, 'Unknown')
                lines.append(f"\n✅ {lib.upper()}")
                lines.append(f"   Description: {description}")
                lines.append(f"   Locations:")
                for file_path, import_stmt in occurrences:
                    lines.append(f"     ├─ {file_path}")
                    lines.append(f"        → {import_stmt}")
        
        if not found_any:
            lines.append("\n⚠️ No standard RSA/crypto libraries detected!")
            lines.append("\nPossible reasons:")
            lines.append("  1. RSA keys handled via file I/O only (no crypto lib needed)")
            lines.append("  2. Cryptography library imported with different name")
            lines.append("  3. JWT library (PyJWT) handling RSA operations internally")
        
        return "\n".join(lines)
    
    def check_pyproject_toml(self) -> Tuple[Dict[str, str], Dict[str, str]]:
        """Check pyproject.toml for email and RSA dependencies."""
        pyproject_path = self.root_dir / "pyproject.toml"
        
        email_deps = {}
        rsa_deps = {}
        
        if not pyproject_path.exists():
            return email_deps, rsa_deps
        
        try:
            with open(pyproject_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            for lib in self.LIBRARIES['email'].keys():
                if lib.lower() in content.lower():
                    for line in content.split('\n'):
                        if lib.lower() in line.lower() and '=' in line:
                            email_deps[lib] = line.strip()
            
            for lib in self.LIBRARIES['rsa'].keys():
                if lib.lower() in content.lower():
                    for line in content.split('\n'):
                        if lib.lower() in line.lower() and '=' in line:
                            rsa_deps[lib] = line.strip()
        
        except Exception as e:
            print(f"⚠️ Error reading pyproject.toml: {e}", file=sys.stderr)
        
        return email_deps, rsa_deps


def main(argv: List[str] | None = None):
    """Main entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Verify EMAIL and RSA library usage"
    )
    parser.add_argument(
        "--root", "-r",
        default=os.path.dirname(os.path.dirname(__file__)),
        help="Repository root directory (default: parent of scripts/)"
    )
    parser.add_argument(
        "--email", "-e",
        action="store_true",
        help="Check email service only"
    )
    parser.add_argument(
        "--rsa", "-s",
        action="store_true",
        help="Check RSA service only"
    )
    parser.add_argument(
        "--quiet", "-q",
        action="store_true",
        help="Minimal output"
    )
    
    args = parser.parse_args(argv)
    root = Path(args.root).resolve()
    
    checker = EmailRSAChecker(str(root))
    
    # Determine what to check
    check_email = args.email or (not args.email and not args.rsa)
    check_rsa = args.rsa or (not args.email and not args.rsa)
    
    if check_email:
        email_findings = checker.scan_email()
        if not args.quiet:
            print(checker.generate_email_report())
    
    if check_rsa:
        rsa_findings = checker.scan_rsa()
        if not args.quiet:
            print(checker.generate_rsa_report())
    
    # Check pyproject.toml
    email_deps, rsa_deps = checker.check_pyproject_toml()
    
    if (email_deps or rsa_deps) and not args.quiet:
        print("\n" + "=" * 70)
        print("📋 DEPENDENCIES IN pyproject.toml")
        print("=" * 70)
        
        if email_deps:
            print("\n📧 EMAIL:")
            for lib, dep_line in email_deps.items():
                print(f"  {dep_line}")
        
        if rsa_deps:
            print("\n🔐 RSA:")
            for lib, dep_line in rsa_deps.items():
                print(f"  {dep_line}")
    
    print("\n" + "=" * 70 + "\n")
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
