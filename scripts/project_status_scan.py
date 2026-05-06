#!/usr/bin/env python3
"""
Comprehensive Project Status Scanner
Author: Acurom AI Assistant
Date: 2025-12-07

This script performs a deep scan of the entire codebase to evaluate:
1. Observability Coverage (Traces, Logs, Metrics)
2. Code Quality (Syntax, Type Hints, Documentation)
3. Security Posture (Secrets, Unsafe Practices)
4. Maintenance Debt (TODOs, FIXMEs)
5. Architecture Compliance (Layer dependencies)
"""

import argparse
import ast
import json
import os
import re
from collections import defaultdict
from pathlib import Path


class ProjectScanner:
    def __init__(self, root_dir: str):
        self.root_dir = Path(root_dir)
        self.app_dir = self.root_dir / "app"

        self.stats = {
            "files_scanned": 0,
            "python_files": 0,
            "loc": 0,
            "layers": defaultdict(int),
            "observability": {
                "has_tracer": 0,
                "has_logging": 0,
                "has_spans": 0,
                "use_cases_with_obs": 0,
                "use_cases_total": 0,
            },
            "issues": {
                "syntax_errors": [],
                "todos": 0,
                "fixmes": 0,
                "hardcoded_secrets": [],
                "print_statements": 0,
                "missing_docstrings": 0,
                "missing_type_hints": 0,
                "suspicious_imports": []
            }
        }

        # Architecture rules: key imports should NOT import from values
        self.arch_rules = {
            "domain": ["infrastructure", "presentation", "application"],
            "application": ["infrastructure", "presentation"],
            # Infrastructure can import domain, but ideally not application (depends on implementation)
        }

    def scan(self):
        """Perform the scan."""
        print(f"🚀 Starting comprehensive scan of {self.root_dir}...")

        for root, dirs, files in os.walk(self.app_dir):
            if "__pycache__" in dirs:
                dirs.remove("__pycache__")

            for file in files:
                if file.endswith(".py"):
                    file_path = Path(root) / file
                    self._scan_file(file_path)

        self._generate_report()

    def _scan_file(self, file_path: Path):
        self.stats["files_scanned"] += 1
        self.stats["python_files"] += 1

        try:
            content = file_path.read_text(encoding="utf-8")
        except Exception as e:
            print(f"❌ Failed to read {file_path}: {e}")
            return

        # LOC
        lines = content.splitlines()
        self.stats["loc"] += len(lines)

        # Determine Layer
        relative_path = file_path.relative_to(self.root_dir)
        path_parts = relative_path.parts
        if len(path_parts) > 1 and path_parts[1] in ["domain", "application", "infrastructure", "presentation", "core", "bootstrap"]:
            layer = path_parts[1]
            self.stats["layers"][layer] += 1
        else:
            layer = "other"

        # Syntax Check
        try:
            tree = ast.parse(content)
        except SyntaxError as e:
            self.stats["issues"]["syntax_errors"].append(f"{relative_path}: {e}")
            return # Cannot analyze AST further

        # Observability Check
        has_tracer = "trace.get_tracer" in content or "import opentelemetry.trace" in content
        has_logging = "logging" in content or "logger" in content
        has_span = "start_as_current_span" in content

        is_use_case = "use_cases" in str(file_path) and not file_path.name.startswith("__")

        if has_tracer: self.stats["observability"]["has_tracer"] += 1
        if has_logging: self.stats["observability"]["has_logging"] += 1
        if has_span: self.stats["observability"]["has_spans"] += 1

        if is_use_case:
            self.stats["observability"]["use_cases_total"] += 1
            if has_tracer and has_span:
                self.stats["observability"]["use_cases_with_obs"] += 1
            else:
                # Debug: identify missing observability
                pass

        # Code Quality & Maintainability
        self.stats["issues"]["todos"] += len(re.findall(r'#\s*TODO', content, re.IGNORECASE))
        self.stats["issues"]["fixmes"] += len(re.findall(r'#\s*FIXME', content, re.IGNORECASE))
        self.stats["issues"]["print_statements"] += len(re.findall(r'print\(', content))

        # Security Scan
        secret_patterns = [
            r'(password|secret|key|token)\s*=\s*["\'][^"\']+["\']',
            r'["\'](sk_live|sk_test)[a-zA-Z0-9]+["\']'
        ]
        for pattern in secret_patterns:
            if re.search(pattern, content, re.IGNORECASE):
                # Exclude test files or config examples
                if "test" not in str(file_path) and "example" not in str(file_path):
                    self.stats["issues"]["hardcoded_secrets"].append(f"{relative_path}: Potential secret found")

        # Architecture Check (Imports)
        if layer in self.arch_rules:
            forbidden = self.arch_rules[layer]
            for node in ast.walk(tree):
                if isinstance(node, (ast.Import, ast.ImportFrom)):
                    module = ""
                    if isinstance(node, ast.ImportFrom) and node.module:
                        module = node.module
                    elif isinstance(node, ast.Import):
                        module = node.names[0].name

                    for forb in forbidden:
                        if module.startswith(f"app.{forb}"):
                            self.stats["issues"]["suspicious_imports"].append(f"{relative_path} imports form {forb} ({module})")

        # Compliance Checks (Docstrings & Type Hints)
        has_docstring = isinstance(ast.get_docstring(tree), str)
        if not has_docstring:
            self.stats["issues"]["missing_docstrings"] += 1

        functions = [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)]
        for func in functions:
            # Check Docstring
            if not ast.get_docstring(func) and not func.name.startswith("_"):
                # Penalize only public functions without docstrings
                # (We count file-level docstrings separately)
                pass

            # Check Type Hints
            has_return_annotation = func.returns is not None
            has_arg_annotations = all(arg.annotation is not None for arg in func.args.args if arg.arg != "self")

            if not (has_return_annotation and has_arg_annotations) and not func.name.startswith("_"):
                 # Just tracking raw count for now might be too noisy,
                 # let's just track "files with 100% type hints" vs "files with missing" could be complex.
                 # Simpler: Count *functions* missing type safety.
                 if "missing_type_hints" not in self.stats["issues"]:
                     self.stats["issues"]["missing_type_hints"] = 0
                 self.stats["issues"]["missing_type_hints"] += 1

    def _generate_report(self):
        print("\n" + "="*50)
        print("📊 CODEBASE STATUS REPORT")
        print("="*50)

        print("\n📂 General Metrics:")
        print(f"   • Total Python Files: {self.stats['python_files']}")
        print(f"   • Total Lines of Code: {self.stats['loc']}")

        print("\n🏗️ Layer Distribution:")
        for layer, count in sorted(self.stats["layers"].items(), key=lambda x: x[1], reverse=True):
            print(f"   • {layer.title()}: {count} files")

        print("\n🔭 Observability Status:")
        print(f"   • Use Cases with Observability: {self.stats['observability']['use_cases_with_obs']}/{self.stats['observability']['use_cases_total']} ({self._percent(self.stats['observability']['use_cases_with_obs'], self.stats['observability']['use_cases_total'])}%)")
        print(f"   • Files with Tracers: {self.stats['observability']['has_tracer']}")
        print(f"   • Files with Spans: {self.stats['observability']['has_spans']}")

        print("\n📜 Compliance & Standards:")
        print(f"   • Files Missing Docstrings: {self.stats['issues']['missing_docstrings']} ({self._percent(self.stats['issues']['missing_docstrings'], self.stats['python_files'])}% of files)")
        missing_types = self.stats["issues"].get("missing_type_hints", 0)
        print(f"   • Public Functions Missing Type Hints: {missing_types}")

        print("\n🔧 Maintainability:")
        print(f"   • TODOs Detected: {self.stats['issues']['todos']}")
        print(f"   • FIXMEs Detected: {self.stats['issues']['fixmes']}")
        print(f"   • Print Statements (Debug): {self.stats['issues']['print_statements']}")


        print("\n🔒 Security:")
        if self.stats['issues']['hardcoded_secrets']:
            print(f"   ⚠️ Found {len(self.stats['issues']['hardcoded_secrets'])} potential hardcoded secrets!")
            for secret in self.stats['issues']['hardcoded_secrets'][:5]:
                print(f"      - {secret}")
            if len(self.stats['issues']['hardcoded_secrets']) > 5:
                print(f"      ...and {len(self.stats['issues']['hardcoded_secrets']) - 5} more")
        else:
            print("   ✅ No obvious hardcoded secrets found.")

        print("\n🧱 Architecture Compliance:")
        if self.stats['issues']['suspicious_imports']:
            print(f"   ⚠️ Found {len(self.stats['issues']['suspicious_imports'])} architecture violations (layers importing from higher layers).")
            # Sample
            for violation in self.stats['issues']['suspicious_imports'][:5]:
                print(f"      - {violation}")
        else:
            print("   ✅ Clean architecture seems respected (basic check).")

        print("\n🚨 Critical Issues:")
        if self.stats['issues']['syntax_errors']:
            print(f"   ❌ SYNTAX ERRORS: {len(self.stats['issues']['syntax_errors'])}")
            for err in self.stats['issues']['syntax_errors']:
                print(f"      - {err}")
        else:
            print("   ✅ No syntax errors found.")

    def _percent(self, num, total):
        if total == 0: return 0
        return round((num / total) * 100, 1)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Project status scanner - scans app/ under given root.")
    parser.add_argument("--root", "-r", default=os.getcwd(), help="Project root directory (default: current working dir).")
    parser.add_argument("--app-dir", default="app", help="Application folder name under root (default: app).")
    parser.add_argument("--json-out", help="Optional path to write JSON summary of scan.")
    parser.add_argument("--quiet", "-q", action="store_true", help="Suppress non-essential output.")
    args = parser.parse_args()

    root = args.root
    scanner = ProjectScanner(root)
    # allow overriding where to scan
    scanner.app_dir = Path(root) / args.app_dir

    scanner.scan()

    if args.json_out:
        try:
            with open(args.json_out, "w", encoding="utf-8") as f:
                json.dump(scanner.stats, f, indent=2, default=list)
            if not args.quiet:
                print(f"Scan written to {args.json_out}")
        except Exception as e:
            print(f"Failed to write JSON output: {e}")
