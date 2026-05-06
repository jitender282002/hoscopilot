#!/usr/bin/env python3
"""
Observability Validation Script
Validates that use case files have proper observability implementation.

Usage:
    python validate_observability.py <file_path>
    python validate_observability.py --check-all
    python validate_observability.py --report
"""

import sys
from dataclasses import dataclass
from pathlib import Path
from typing import List, Dict


@dataclass
class ValidationResult:
    """Result of observability validation."""
    file_path: Path
    has_opentelemetry: bool
    has_tracer: bool
    has_span: bool
    has_logger: bool
    has_audit_logger: bool
    has_span_attributes: bool
    has_span_status: bool
    has_error_handling: bool
    issues: List[str]

    @property
    def is_complete(self) -> bool:
        """Check if observability is complete."""
        return (
            self.has_opentelemetry and
            self.has_tracer and
            self.has_span and
            self.has_logger and
            len(self.issues) == 0
        )

    @property
    def score(self) -> float:
        """Calculate completion score (0-100)."""
        checks = [
            self.has_opentelemetry,
            self.has_tracer,
            self.has_span,
            self.has_logger,
            self.has_span_attributes,
            self.has_span_status,
            self.has_error_handling,
        ]
        return (sum(checks) / len(checks)) * 100


class ObservabilityValidator:
    """Validates observability implementation in use case files."""

    def __init__(self, file_path: Path):
        self.file_path = file_path
        self.content = file_path.read_text()
        self.lines = self.content.split('\n')

    def validate(self) -> ValidationResult:
        """Perform validation checks."""
        issues = []

        # Check for OpenTelemetry import
        has_opentelemetry = 'import opentelemetry.trace' in self.content
        if not has_opentelemetry:
            issues.append("Missing OpenTelemetry import")

        # Check for tracer declaration
        has_tracer = 'tracer = trace.get_tracer' in self.content
        if not has_tracer:
            issues.append("Missing tracer declaration")

        # Check for span usage
        has_span = 'tracer.start_as_current_span' in self.content
        if not has_span:
            issues.append("Missing span wrapper in execute method")

        # Check for logger
        has_logger = 'self._logger' in self.content
        if not has_logger:
            issues.append("Missing logger usage")

        # Check for audit logger (if needed)
        needs_audit = self._needs_audit_logging()
        has_audit_logger = 'self._audit_logger' in self.content
        if needs_audit and not has_audit_logger:
            issues.append("Missing audit logger for write operation")

        # Check for span attributes
        has_span_attributes = 'span.set_attribute' in self.content
        if has_span and not has_span_attributes:
            issues.append("No span attributes set")

        # Check for span status
        has_span_status = 'span.set_status' in self.content
        if has_span and not has_span_status:
            issues.append("Missing span status setting")

        # Check for error handling
        has_error_handling = self._check_error_handling()
        if has_span and not has_error_handling:
            issues.append("Missing proper error handling with span status")

        return ValidationResult(
            file_path=self.file_path,
            has_opentelemetry=has_opentelemetry,
            has_tracer=has_tracer,
            has_span=has_span,
            has_logger=has_logger,
            has_audit_logger=has_audit_logger if needs_audit else True,
            has_span_attributes=has_span_attributes,
            has_span_status=has_span_status,
            has_error_handling=has_error_handling,
            issues=issues,
        )

    def _needs_audit_logging(self) -> bool:
        """Check if file should have audit logging."""
        filename = self.file_path.stem.lower()
        return any(word in filename for word in [
            'create', 'update', 'delete', 'change', 'set',
            'activate', 'deactivate', 'restore', 'login', 'password'
        ])

    def _check_error_handling(self) -> bool:
        """Check if proper error handling exists."""
        # Look for try-except with span status
        has_try = 'try:' in self.content
        has_except = 'except' in self.content
        has_error_status = 'StatusCode.ERROR' in self.content

        return has_try and has_except and has_error_status


def validate_file(file_path: Path) -> ValidationResult:
    """Validate a single file."""
    validator = ObservabilityValidator(file_path)
    return validator.validate()


def print_result(result: ValidationResult, verbose: bool = False):
    """Print validation result."""
    status = "✅" if result.is_complete else "⚠️" if result.score > 50 else "❌"
    print(f"{status} {result.file_path.name} ({result.score:.0f}%)")

    if verbose or not result.is_complete:
        if result.issues:
            for issue in result.issues:
                print(f"   - {issue}")
        print()


def check_all_files(base_dir: Path) -> Dict[str, List[ValidationResult]]:
    """Check all use case files."""
    results = {
        'complete': [],
        'partial': [],
        'missing': [],
    }

    use_case_files = list(base_dir.rglob('use_cases/*.py'))
    use_case_files = [f for f in use_case_files if f.name != '__init__.py']

    for file_path in sorted(use_case_files):
        result = validate_file(file_path)

        if result.is_complete:
            results['complete'].append(result)
        elif result.score > 0:
            results['partial'].append(result)
        else:
            results['missing'].append(result)

    return results


def generate_report(base_dir: Path):
    """Generate a comprehensive report."""
    print("\n" + "="*80)
    print("OBSERVABILITY VALIDATION REPORT")
    print("="*80 + "\n")

    results = check_all_files(base_dir)

    total = len(results['complete']) + len(results['partial']) + len(results['missing'])
    complete_pct = (len(results['complete']) / total * 100) if total > 0 else 0

    print("📊 Summary:")
    print(f"   Total files: {total}")
    print(f"   ✅ Complete: {len(results['complete'])} ({complete_pct:.1f}%)")
    print(f"   ⚠️  Partial: {len(results['partial'])}")
    print(f"   ❌ Missing: {len(results['missing'])}")
    print()

    if results['missing']:
        print("❌ Files Missing Observability:")
        print("-" * 80)
        for result in results['missing']:
            print_result(result, verbose=True)

    if results['partial']:
        print("\n⚠️  Files with Partial Observability:")
        print("-" * 80)
        for result in results['partial']:
            print_result(result, verbose=True)

    if results['complete']:
        print(f"\n✅ Complete Files ({len(results['complete'])}):")
        print("-" * 80)
        for result in results['complete'][:10]:  # Show first 10
            print_result(result)
        if len(results['complete']) > 10:
            print(f"   ... and {len(results['complete']) - 10} more")

    print("\n" + "="*80)
    print(f"Overall Completion: {complete_pct:.1f}%")
    print("="*80 + "\n")


def main():
    """Main entry point."""
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python validate_observability.py <file_path>")
        print("  python validate_observability.py --check-all")
        print("  python validate_observability.py --report")
        sys.exit(1)

    if sys.argv[1] == '--check-all':
        base_dir = Path('app/application')
        results = check_all_files(base_dir)

        print("\n✅ Complete:")
        for result in results['complete']:
            print(f"  {result.file_path.relative_to(base_dir)}")

        print("\n⚠️  Partial:")
        for result in results['partial']:
            print(f"  {result.file_path.relative_to(base_dir)} ({result.score:.0f}%)")

        print("\n❌ Missing:")
        for result in results['missing']:
            print(f"  {result.file_path.relative_to(base_dir)}")

    elif sys.argv[1] == '--report':
        base_dir = Path('app/application')
        generate_report(base_dir)

    else:
        file_path = Path(sys.argv[1])
        if not file_path.exists():
            print(f"❌ File not found: {file_path}")
            sys.exit(1)

        result = validate_file(file_path)
        print_result(result, verbose=True)

        if result.is_complete:
            print("✅ Observability implementation is complete!")
        else:
            print(f"⚠️  Observability score: {result.score:.0f}%")
            print("\nRecommendations:")
            for issue in result.issues:
                print(f"  - Fix: {issue}")


if __name__ == '__main__':
    main()
