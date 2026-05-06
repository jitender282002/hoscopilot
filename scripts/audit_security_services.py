"""
Comprehensive audit of all security services in the application:
  - JWT token generation and validation
  - Password hashing and verification
  - RSA key management
  - Email service
  - User invitation system
  - Password reset token system
  - Session management
  - CSRF protection
"""
import ast
import os
import sys
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional


@dataclass
class ServiceCheck:
    """Result of a service check."""
    service: str
    component: str
    status: str  # 'found', 'missing', 'partial'
    location: str
    details: str
    required: bool

class SecurityServicesAuditor:
    """Audit all security-related services."""

    SERVICES = {
        'jwt': {
            'description': 'JWT token generation, validation, and refresh',
            'required_files': [
                'app/core/security/jwt_rsa.py',
                'app/core/security/password.py',
            ],
            'required_methods': [
                'generate_token',
                'validate_token',
                'refresh_token',
                'decode_token',
            ],
            'required_endpoints': [
                '/api/v1/admin-users/auth/login',
                '/api/v1/admin-users/auth/refresh',
                '/api/v1/org-users/auth/login',
                '/api/v1/org-users/auth/refresh',
            ],
            'required_in_openapi': True,
        },
        'password': {
            'description': 'Password hashing, verification, and management',
            'required_files': [
                'app/core/security/password.py',
            ],
            'required_methods': [
                'hash_password',
                'verify_password',
                'generate_password_hash',
            ],
            'required_endpoints': [
                '/api/v1/admin-users/change-password',
                '/api/v1/org-users/auth/change-password',
                '/api/v1/org-users/reset-password',
            ],
            'required_in_openapi': True,
        },
        'rsa': {
            'description': 'RSA key management and JWKS endpoint',
            'required_files': [
                'app/core/security/rsa_keys.py',
                'app/core/lifespan/rsa_loader.py',
                'app/core/lifespan/jwks_loader.py',
            ],
            'required_methods': [
                'load_private_key',
                'load_public_key',
                'get_jwks',
                'validate_key',
            ],
            'required_endpoints': [
                '/.well-known/jwks.json',
            ],
            'required_in_openapi': False,
        },
        'email': {
            'description': 'Email service for invitations and password reset',
            'required_files': [
                'app/infrastructure/email/email_service.py',
            ],
            'required_methods': [
                'send',
                'send_async',
                'send_template',
            ],
            'required_endpoints': [],
            'required_in_openapi': False,
        },
        'invitation': {
            'description': 'User invitation system with token verification',
            'required_files': [
                'app/application/org_users/use_cases/invite/',
                'app/infrastructure/invitations/',
            ],
            'required_methods': [
                'create_invitation',
                'verify_invitation_token',
                'accept_invitation',
                'send_invitation_email',
            ],
            'required_endpoints': [
                '/api/v1/org-users/invite',
                '/api/v1/org-users/invite/verify',
                '/api/v1/org-users/invite/accept',
            ],
            'required_in_openapi': True,
        },
        'password_reset': {
            'description': 'Password reset token generation and verification',
            'required_files': [
                'app/domain/password_reset_tokens/',
                'app/infrastructure/password_reset_tokens/',
            ],
            'required_methods': [
                'create_reset_token',
                'verify_reset_token',
                'reset_password',
                'send_reset_email',
            ],
            'required_endpoints': [
                '/api/v1/org-users/request-password-reset',
                '/api/v1/org-users/reset-password',
            ],
            'required_in_openapi': True,
        },
        'session': {
            'description': 'Session and token blacklist management',
            'required_files': [
                'app/infrastructure/redis/',
            ],
            'required_methods': [
                'blacklist_token',
                'is_token_blacklisted',
                'clear_session',
            ],
            'required_endpoints': [
                '/api/v1/admin-users/auth/logout',
                '/api/v1/org-users/auth/logout',
            ],
            'required_in_openapi': True,
        },
        'csrf': {
            'description': 'CSRF protection for cookie-based auth',
            'required_files': [
                'app/core/middleware/',
            ],
            'required_methods': [
                'validate_csrf',
                'generate_csrf_token',
            ],
            'required_endpoints': [],
            'required_in_openapi': False,
        },
        'audit_logging': {
            'description': 'Security event audit logging',
            'required_files': [
                'app/infrastructure/audit_logs/',
                'app/application/audit_logs/',
            ],
            'required_methods': [
                'log_login_attempt',
                'log_password_change',
                'log_failed_auth',
            ],
            'required_endpoints': [],
            'required_in_openapi': False,
        },
    }

    def __init__(self, root_dir: str):
        self.root_dir = Path(root_dir)
        self.checks: List[ServiceCheck] = []

    def audit_all(self):
        """Run all audits."""
        print("\n🔐 SECURITY SERVICES AUDIT")
        print("=" * 80)

        for service_name, service_info in self.SERVICES.items():
            print(f"\n📋 Auditing {service_name.upper()}: {service_info['description']}")
            print("─" * 80)
            self._audit_service(service_name, service_info)

        self._generate_report()

    def _audit_service(self, service_name: str, service_info: Dict):
        """Audit a specific service."""

        # Check 1: Required files exist
        print(f"\n  1️⃣ Checking required files...")
        for file_pattern in service_info['required_files']:
            result = self._check_file_exists(file_pattern)
            self.checks.append(result)
            status_icon = "✅" if result.status == "found" else "❌"
            print(f"     {status_icon} {result.location}")

        # Check 2: Required methods implemented
        print(f"\n  2️⃣ Checking required methods...")
        for method in service_info['required_methods']:
            result = self._check_method_exists(service_name, method)
            self.checks.append(result)
            status_icon = "✅" if result.status == "found" else "❓"
            print(f"     {status_icon} {method}() - {result.details}")

        # Check 3: Required endpoints implemented
        if service_info['required_endpoints']:
            print(f"\n  3️⃣ Checking required endpoints...")
            for endpoint in service_info['required_endpoints']:
                result = self._check_endpoint_exists(endpoint)
                self.checks.append(result)
                status_icon = "✅" if result.status == "found" else "❓"
                print(f"     {status_icon} {endpoint}")

        # Check 4: OpenAPI documentation
        if service_info['required_in_openapi']:
            print(f"\n  4️⃣ Checking OpenAPI documentation...")
            result = self._check_openapi_documented(service_name)
            self.checks.append(result)
            status_icon = "✅" if result.status == "found" else "⚠️"
            print(f"     {status_icon} {result.details}")

        # Check 5: Error handling
        print(f"\n  5️⃣ Checking error handling...")
        result = self._check_error_handling(service_name)
        self.checks.append(result)
        status_icon = "✅" if result.status == "found" else "⚠️"
        print(f"     {status_icon} {result.details}")

        # Check 6: Tests exist
        print(f"\n  6️⃣ Checking test coverage...")
        result = self._check_tests_exist(service_name)
        self.checks.append(result)
        status_icon = "✅" if result.status == "found" else "⚠️"
        print(f"     {status_icon} {result.details}")

    def _check_file_exists(self, file_pattern: str) -> ServiceCheck:
        """Check if a file or directory exists."""
        full_path = self.root_dir / file_pattern

        if full_path.exists():
            return ServiceCheck(
                service=self._get_service_from_path(file_pattern),
                component="file",
                status="found",
                location=file_pattern,
                details=f"Found at {full_path}",
                required=True
            )
        else:
            return ServiceCheck(
                service=self._get_service_from_path(file_pattern),
                component="file",
                status="missing",
                location=file_pattern,
                details=f"Not found: {file_pattern}",
                required=True
            )

    def _check_method_exists(self, service_name: str, method_name: str) -> ServiceCheck:
        """Check if a method exists in service files."""
        service_info = self.SERVICES.get(service_name, {})

        for file_pattern in service_info.get('required_files', []):
            full_path = self.root_dir / file_pattern

            if full_path.is_file():
                try:
                    with open(full_path, 'r', encoding='utf-8') as f:
                        content = f.read()

                    tree = ast.parse(content)

                    for node in ast.walk(tree):
                        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                            if method_name in node.name or node.name.startswith(method_name):
                                return ServiceCheck(
                                    service=service_name,
                                    component="method",
                                    status="found",
                                    location=str(file_pattern),
                                    details=f"Found: {node.name}()",
                                    required=True
                                )
                except Exception:
                    pass

            elif full_path.is_dir():
                for py_file in full_path.rglob('*.py'):
                    try:
                        with open(py_file, 'r', encoding='utf-8') as f:
                            content = f.read()

                        tree = ast.parse(content)

                        for node in ast.walk(tree):
                            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                                if method_name in node.name or node.name.startswith(method_name):
                                    return ServiceCheck(
                                        service=service_name,
                                        component="method",
                                        status="found",
                                        location=str(py_file.relative_to(self.root_dir)),
                                        details=f"Found: {node.name}()",
                                        required=True
                                    )
                    except Exception:
                        pass

        return ServiceCheck(
            service=service_name,
            component="method",
            status="missing",
            location="unknown",
            details=f"Method {method_name}() not found",
            required=True
        )

    def _check_endpoint_exists(self, endpoint: str) -> ServiceCheck:
        """Check if an endpoint is implemented in routers."""
        router_dir = self.root_dir / "app/presentation/v1"

        if not router_dir.exists():
            return ServiceCheck(
                service="api",
                component="endpoint",
                status="missing",
                location=endpoint,
                details=f"Router directory not found",
                required=True
            )

        for router_file in router_dir.rglob("router.py"):
            try:
                with open(router_file, 'r', encoding='utf-8') as f:
                    content = f.read()

                # Check for endpoint path
                if endpoint in content or endpoint.replace('/api/v1', '') in content:
                    return ServiceCheck(
                        service="api",
                        component="endpoint",
                        status="found",
                        location=str(router_file.relative_to(self.root_dir)),
                        details=f"Endpoint found in router",
                        required=True
                    )
            except Exception:
                pass

        return ServiceCheck(
            service="api",
            component="endpoint",
            status="missing",
            location=endpoint,
            details=f"Endpoint not found in any router",
            required=True
        )

    def _check_openapi_documented(self, service_name: str) -> ServiceCheck:
        """Check if service is documented in OpenAPI."""
        openapi_path = self.root_dir / "app/presentation/v1/docs/openapi_config.py"

        if not openapi_path.exists():
            return ServiceCheck(
                service=service_name,
                component="openapi",
                status="missing",
                location="openapi_config.py",
                details="OpenAPI config file not found",
                required=False
            )

        try:
            with open(openapi_path, 'r', encoding='utf-8') as f:
                content = f.read()

            if service_name in content.lower() or service_name.replace('_', ' ') in content.lower():
                return ServiceCheck(
                    service=service_name,
                    component="openapi",
                    status="found",
                    location="openapi_config.py",
                    details="Service documented in OpenAPI",
                    required=False
                )
        except Exception:
            pass

        return ServiceCheck(
            service=service_name,
            component="openapi",
            status="missing",
            location="openapi_config.py",
            details="Service not documented in OpenAPI",
            required=False
        )

    def _check_error_handling(self, service_name: str) -> ServiceCheck:
        """Check if service has proper error handling."""
        service_info = self.SERVICES.get(service_name, {})

        for file_pattern in service_info.get('required_files', []):
            full_path = self.root_dir / file_pattern

            if full_path.is_file():
                try:
                    with open(full_path, 'r', encoding='utf-8') as f:
                        content = f.read()

                    if 'try:' in content or 'except' in content or 'raise' in content:
                        return ServiceCheck(
                            service=service_name,
                            component="error_handling",
                            status="found",
                            location=str(file_pattern),
                            details="Error handling implemented",
                            required=True
                        )
                except Exception:
                    pass

            elif full_path.is_dir():
                for py_file in full_path.rglob('*.py'):
                    try:
                        with open(py_file, 'r', encoding='utf-8') as f:
                            content = f.read()

                        if 'try:' in content or 'except' in content or 'raise' in content:
                            return ServiceCheck(
                                service=service_name,
                                component="error_handling",
                                status="found",
                                location=str(py_file.relative_to(self.root_dir)),
                                details="Error handling implemented",
                                required=True
                            )
                    except Exception:
                        pass

        return ServiceCheck(
            service=service_name,
            component="error_handling",
            status="missing",
            location="unknown",
            details="No error handling found",
            required=True
        )

    def _check_tests_exist(self, service_name: str) -> ServiceCheck:
        """Check if tests exist for the service."""
        test_patterns = [
            f"tests/unit/test_{service_name}*.py",
            f"tests/integration/test_{service_name}*.py",
        ]

        for pattern in test_patterns:
            for test_file in self.root_dir.glob(pattern):
                if test_file.exists():
                    return ServiceCheck(
                        service=service_name,
                        component="tests",
                        status="found",
                        location=str(test_file.relative_to(self.root_dir)),
                        details="Tests found",
                        required=False
                    )

        return ServiceCheck(
            service=service_name,
            component="tests",
            status="missing",
            location="tests/",
            details="No tests found",
            required=False
        )

    def _get_service_from_path(self, path: str) -> str:
        """Extract service name from file path."""
        if 'jwt' in path:
            return 'jwt'
        elif 'password' in path:
            return 'password'
        elif 'rsa' in path:
            return 'rsa'
        elif 'email' in path:
            return 'email'
        elif 'invitation' in path or 'invite' in path:
            return 'invitation'
        elif 'password_reset' in path or 'reset_token' in path:
            return 'password_reset'
        elif 'session' in path or 'logout' in path:
            return 'session'
        elif 'csrf' in path:
            return 'csrf'
        elif 'audit' in path:
            return 'audit_logging'
        return 'unknown'

    def _generate_report(self):
        """Generate final audit report."""
        print("\n\n" + "=" * 80)
        print("📊 AUDIT SUMMARY")
        print("=" * 80)

        # Group by service
        by_service = defaultdict(list)
        for check in self.checks:
            by_service[check.service].append(check)

        # Summary stats
        total_checks = len(self.checks)
        passed_checks = sum(1 for c in self.checks if c.status == "found")
        missing_checks = sum(1 for c in self.checks if c.status == "missing")
        partial_checks = sum(1 for c in self.checks if c.status == "partial")

        print(f"\nTotal Checks: {total_checks}")
        print(f"✅ Found: {passed_checks}")
        print(f"❌ Missing: {missing_checks}")
        print(f"⚠️ Partial: {partial_checks}")
        print(f"Coverage: {int(passed_checks/total_checks*100)}%")

        # Critical issues
        critical = [c for c in self.checks if c.required and c.status != "found"]

        if critical:
            print(f"\n🚨 CRITICAL ISSUES ({len(critical)}):")
            for check in critical:
                print(f"   ❌ {check.service.upper()}: {check.component}")
                print(f"      → {check.details}")

        # Service health
        print(f"\n🏥 SERVICE HEALTH:")
        for service_name in sorted(self.SERVICES.keys()):
            service_checks = by_service.get(service_name, [])
            if service_checks:
                found = sum(1 for c in service_checks if c.status == "found")
                total = len(service_checks)
                health = int(found/total*100) if total > 0 else 0

                if health == 100:
                    icon = "✅"
                elif health >= 75:
                    icon = "🟡"
                elif health >= 50:
                    icon = "🟠"
                else:
                    icon = "🔴"

                print(f"   {icon} {service_name.upper():20} {found}/{total} ({health}%)")

        print("\n" + "=" * 80 + "\n")


def main(argv: Optional[List[str]] = None):
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(
        description="Audit all security services in the application"
    )
    parser.add_argument(
        "--root", "-r",
        default=os.path.dirname(os.path.dirname(__file__)),
        help="Repository root directory"
    )
    parser.add_argument(
        "--service", "-s",
        choices=['jwt', 'password', 'rsa', 'email', 'invitation', 'password_reset', 'session', 'csrf', 'audit_logging'],
        help="Audit specific service only"
    )
    parser.add_argument(
        "--json", "-j",
        action="store_true",
        help="Output as JSON"
    )

    args = parser.parse_args(argv)
    root = Path(args.root).resolve()

    auditor = SecurityServicesAuditor(str(root))
    auditor.audit_all()

    return 0


if __name__ == "__main__":
    sys.exit(main())
