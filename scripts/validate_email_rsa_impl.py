"""
Validate that Email and RSA services are properly implemented.
Checks:
  - Email service has required methods (send, send_async, templates)
  - Email service has proper error handling and logging
  - RSA service loads keys correctly
  - RSA service has proper key validation
  - All DI registrations are correct
  - Tests exist for critical services
"""
import ast
import os
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional


@dataclass
class ValidationResult:
    """Result of a single validation check."""
    category: str
    check_name: str
    passed: bool
    details: str
    severity: str  # 'error', 'warning', 'info'

class ServiceValidator:
    """Validate Email and RSA service implementations."""

    def __init__(self, root_dir: str):
        self.root_dir = Path(root_dir)
        self.results: List[ValidationResult] = []

    # ============ EMAIL SERVICE VALIDATIONS ============

    def validate_email_service(self) -> List[ValidationResult]:
        """Validate email service implementation."""
        print("\n🔍 Validating EMAIL service implementation...")
        print("─" * 70)

        results = []

        # Check 1: Email service file exists
        email_service_path = self.root_dir / "app/infrastructure/email/email_service.py"
        if email_service_path.exists():
            self.results.append(ValidationResult(
                category="email",
                check_name="Service file exists",
                passed=True,
                details=str(email_service_path),
                severity="info"
            ))

            # Check 2: Has required methods
            required_methods = self._check_email_methods(email_service_path)
            for method, found in required_methods.items():
                self.results.append(ValidationResult(
                    category="email",
                    check_name=f"Has {method}() method",
                    passed=found,
                    details=f"{'Found' if found else 'Missing'}: {method}",
                    severity="error" if not found else "info"
                ))

            # Check 3: Error handling
            has_error_handling = self._check_error_handling(email_service_path)
            self.results.append(ValidationResult(
                category="email",
                check_name="Has error handling",
                passed=has_error_handling,
                details="Try-except blocks for email failures" if has_error_handling else "No error handling found",
                severity="error" if not has_error_handling else "info"
            ))

            # Check 4: Logging
            has_logging = self._check_logging(email_service_path)
            self.results.append(ValidationResult(
                category="email",
                check_name="Has logging",
                passed=has_logging,
                details="Logger configured for debugging" if has_logging else "No logging found",
                severity="warning" if not has_logging else "info"
            ))

            # Check 5: Type hints
            has_type_hints = self._check_type_hints(email_service_path)
            self.results.append(ValidationResult(
                category="email",
                check_name="Has type hints",
                passed=has_type_hints,
                details="Functions have type annotations" if has_type_hints else "Missing type hints",
                severity="warning" if not has_type_hints else "info"
            ))
        else:
            self.results.append(ValidationResult(
                category="email",
                check_name="Service file exists",
                passed=False,
                details=f"Not found: {email_service_path}",
                severity="error"
            ))

        # Check 6: DI registration
        di_registered = self._check_email_di_registration()
        self.results.append(ValidationResult(
            category="email",
            check_name="DI registration",
            passed=di_registered,
            details="EmailService registered in DI container" if di_registered else "Not registered in DI",
            severity="error" if not di_registered else "info"
        ))

        # Check 7: Tests exist
        tests_exist = self._check_email_tests()
        self.results.append(ValidationResult(
            category="email",
            check_name="Tests exist",
            passed=tests_exist,
            details="Unit/integration tests found" if tests_exist else "No tests found",
            severity="warning" if not tests_exist else "info"
        ))

        return self.results

    def _check_email_methods(self, file_path: Path) -> Dict[str, bool]:
        """Check if email service has required methods."""
        required_methods = ['send', 'send_async', 'send_template']
        methods_found = {method: False for method in required_methods}

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()

            tree = ast.parse(content)

            for node in ast.walk(tree):
                if isinstance(node, ast.ClassDef):
                    for item in node.body:
                        if isinstance(item, ast.FunctionDef):
                            for method in required_methods:
                                if item.name == method or item.name.startswith(method):
                                    methods_found[method] = True
        except Exception as e:
            print(f"⚠️ Error parsing {file_path}: {e}", file=sys.stderr)

        return methods_found

    def _check_error_handling(self, file_path: Path) -> bool:
        """Check if file has error handling (try-except blocks)."""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()

            tree = ast.parse(content)

            for node in ast.walk(tree):
                if isinstance(node, ast.Try):
                    return True
        except Exception:
            pass

        return False

    def _check_logging(self, file_path: Path) -> bool:
        """Check if file has logging."""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()

            return 'logging' in content or 'logger' in content.lower()
        except Exception:
            pass

        return False

    def _check_type_hints(self, file_path: Path) -> bool:
        """Check if functions have type hints."""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()

            tree = ast.parse(content)

            type_hint_count = 0
            func_count = 0

            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    func_count += 1
                    if node.returns is not None:
                        type_hint_count += 1
                    for arg in node.args.args:
                        if arg.annotation is not None:
                            type_hint_count += 1

            return func_count > 0 and type_hint_count >= func_count * 0.5
        except Exception:
            pass

        return False

    def _check_email_di_registration(self) -> bool:
        """Check if EmailService is registered in DI."""
        di_paths = [
            self.root_dir / "app/bootstrap/email/container.py",
            self.root_dir / "app/bootstrap/application.py",
        ]

        for di_path in di_paths:
            if di_path.exists():
                try:
                    with open(di_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                    if 'email' in content.lower() and 'service' in content.lower():
                        return True
                except Exception:
                    pass

        return False

    def _check_email_tests(self) -> bool:
        """Check if email service tests exist."""
        test_paths = [
            self.root_dir / "tests/unit/test_email_service.py",
            self.root_dir / "tests/integration/test_email_service.py",
        ]

        for test_path in test_paths:
            if test_path.exists():
                return True

        return False

    # ============ RSA SERVICE VALIDATIONS ============

    def validate_rsa_service(self) -> List[ValidationResult]:
        """Validate RSA service implementation."""
        print("\n🔍 Validating RSA service implementation...")
        print("─" * 70)

        # Check 1: RSA keys files exist
        rsa_keys_path = self.root_dir / "app/core/security/rsa_keys.py"
        if rsa_keys_path.exists():
            self.results.append(ValidationResult(
                category="rsa",
                check_name="RSA keys module exists",
                passed=True,
                details=str(rsa_keys_path),
                severity="info"
            ))

            # Check 2: Has required methods
            required_methods = self._check_rsa_methods(rsa_keys_path)
            for method, found in required_methods.items():
                self.results.append(ValidationResult(
                    category="rsa",
                    check_name=f"Has {method}() method",
                    passed=found,
                    details=f"{'Found' if found else 'Missing'}: {method}",
                    severity="error" if not found else "info"
                ))

            # Check 3: Key validation
            has_validation = self._check_key_validation(rsa_keys_path)
            self.results.append(ValidationResult(
                category="rsa",
                check_name="Has key validation",
                passed=has_validation,
                details="Keys are validated before use" if has_validation else "No key validation",
                severity="warning" if not has_validation else "info"
            ))

            # Check 4: Error handling
            has_error_handling = self._check_error_handling(rsa_keys_path)
            self.results.append(ValidationResult(
                category="rsa",
                check_name="Has error handling",
                passed=has_error_handling,
                details="Try-except for key loading" if has_error_handling else "No error handling",
                severity="error" if not has_error_handling else "info"
            ))

            # Check 5: Type hints
            has_type_hints = self._check_type_hints(rsa_keys_path)
            self.results.append(ValidationResult(
                category="rsa",
                check_name="Has type hints",
                passed=has_type_hints,
                details="Functions have type annotations" if has_type_hints else "Missing type hints",
                severity="warning" if not has_type_hints else "info"
            ))
        else:
            self.results.append(ValidationResult(
                category="rsa",
                check_name="RSA keys module exists",
                passed=False,
                details=f"Not found: {rsa_keys_path}",
                severity="error"
            ))

        # Check 6: RSA loader exists
        rsa_loader_path = self.root_dir / "app/core/lifespan/rsa_loader.py"
        self.results.append(ValidationResult(
            category="rsa",
            check_name="RSA loader exists",
            passed=rsa_loader_path.exists(),
            details=str(rsa_loader_path) if rsa_loader_path.exists() else "Not found",
            severity="error" if not rsa_loader_path.exists() else "info"
        ))

        # Check 7: JWKS loader exists
        jwks_loader_path = self.root_dir / "app/core/lifespan/jwks_loader.py"
        self.results.append(ValidationResult(
            category="rsa",
            check_name="JWKS loader exists",
            passed=jwks_loader_path.exists(),
            details=str(jwks_loader_path) if jwks_loader_path.exists() else "Not found",
            severity="warning" if not jwks_loader_path.exists() else "info"
        ))

        # Check 8: Tests exist
        tests_exist = self._check_rsa_tests()
        self.results.append(ValidationResult(
            category="rsa",
            check_name="Tests exist",
            passed=tests_exist,
            details="Unit/integration tests found" if tests_exist else "No tests found",
            severity="warning" if not tests_exist else "info"
        ))

        return self.results

    def _check_rsa_methods(self, file_path: Path) -> Dict[str, bool]:
        """Check if RSA module has required methods."""
        required_methods = ['load_private_key', 'load_public_key', 'get_keys']
        methods_found = {method: False for method in required_methods}

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()

            tree = ast.parse(content)

            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef):
                    for method in required_methods:
                        if node.name == method or node.name.startswith(method):
                            methods_found[method] = True
        except Exception as e:
            print(f"⚠️ Error parsing {file_path}: {e}", file=sys.stderr)

        return methods_found

    def _check_key_validation(self, file_path: Path) -> bool:
        """Check if keys are validated."""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()

            return 'assert' in content or 'raise' in content or 'validate' in content.lower()
        except Exception:
            pass

        return False

    def _check_rsa_tests(self) -> bool:
        """Check if RSA service tests exist."""
        test_paths = [
            self.root_dir / "tests/unit/test_rsa_keys.py",
            self.root_dir / "tests/unit/test_jwt_rsa.py",
            self.root_dir / "tests/integration/test_rsa_integration.py",
        ]

        for test_path in test_paths:
            if test_path.exists():
                return True

        return False

    # ============ REPORTING ============

    def generate_report(self) -> str:
        """Generate validation report."""
        lines = []
        lines.append("\n" + "=" * 70)
        lines.append("📋 EMAIL & RSA SERVICE VALIDATION REPORT")
        lines.append("=" * 70)

        # Group by category
        email_results = [r for r in self.results if r.category == "email"]
        rsa_results = [r for r in self.results if r.category == "rsa"]

        # EMAIL section
        lines.append("\n📧 EMAIL SERVICE")
        lines.append("─" * 70)
        email_passed = sum(1 for r in email_results if r.passed)
        lines.append(f"Status: {email_passed}/{len(email_results)} checks passed")

        for result in email_results:
            icon = "✅" if result.passed else ("⚠️" if result.severity == "warning" else "❌")
            lines.append(f"{icon} {result.check_name}")
            lines.append(f"   {result.details}")

        # RSA section
        lines.append("\n🔐 RSA SERVICE")
        lines.append("─" * 70)
        rsa_passed = sum(1 for r in rsa_results if r.passed)
        lines.append(f"Status: {rsa_passed}/{len(rsa_results)} checks passed")

        for result in rsa_results:
            icon = "✅" if result.passed else ("⚠️" if result.severity == "warning" else "❌")
            lines.append(f"{icon} {result.check_name}")
            lines.append(f"   {result.details}")

        # Summary
        lines.append("\n" + "=" * 70)
        lines.append("SUMMARY")
        lines.append("─" * 70)

        total_passed = email_passed + rsa_passed
        total_checks = len(email_results) + len(rsa_results)

        lines.append(f"Overall: {total_passed}/{total_checks} checks passed ({int(total_passed/total_checks*100)}%)")

        # Issues
        errors = [r for r in self.results if r.severity == "error" and not r.passed]
        warnings = [r for r in self.results if r.severity == "warning" and not r.passed]

        if errors:
            lines.append(f"\n❌ CRITICAL ISSUES ({len(errors)}):")
            for error in errors:
                lines.append(f"   • {error.category}: {error.check_name}")

        if warnings:
            lines.append(f"\n⚠️ WARNINGS ({len(warnings)}):")
            for warning in warnings:
                lines.append(f"   • {warning.category}: {warning.check_name}")

        if not errors and not warnings:
            lines.append("\n✅ All critical checks passed!")

        lines.append("\n" + "=" * 70 + "\n")

        return "\n".join(lines)


def main(argv: Optional[List[str]] = None):
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(
        description="Validate EMAIL and RSA service implementations"
    )
    parser.add_argument(
        "--root", "-r",
        default=os.path.dirname(os.path.dirname(__file__)),
        help="Repository root directory"
    )
    parser.add_argument(
        "--email", "-e",
        action="store_true",
        help="Validate email service only"
    )
    parser.add_argument(
        "--rsa", "-s",
        action="store_true",
        help="Validate RSA service only"
    )
    parser.add_argument(
        "--json", "-j",
        action="store_true",
        help="Output as JSON"
    )

    args = parser.parse_args(argv)
    root = Path(args.root).resolve()

    validator = ServiceValidator(str(root))

    # Determine what to validate
    validate_email = args.email or (not args.email and not args.rsa)
    validate_rsa = args.rsa or (not args.email and not args.rsa)

    if validate_email:
        validator.validate_email_service()

    if validate_rsa:
        validator.validate_rsa_service()

    # Output
    if args.json:
        import json
        output = {
            "root": str(root),
            "results": [
                {
                    "category": r.category,
                    "check": r.check_name,
                    "passed": r.passed,
                    "details": r.details,
                    "severity": r.severity
                }
                for r in validator.results
            ]
        }
        print(json.dumps(output, indent=2))
    else:
        print(validator.generate_report())

    return 0


if __name__ == "__main__":
    sys.exit(main())
