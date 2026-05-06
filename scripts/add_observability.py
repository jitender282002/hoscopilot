#!/usr/bin/env python3
"""
Observability Enhancement Script
Automatically adds OpenTelemetry tracing and audit logging to use case files.

Usage:
    python add_observability.py <file_path>
    python add_observability.py --batch <directory>
"""

import re
import sys
from pathlib import Path
from typing import Tuple, Optional


class ObservabilityEnhancer:
    """Adds observability features to Python use case files."""
    
    OPENTELEMETRY_IMPORTS = """import opentelemetry.trace as trace
from typing import Any"""
    
    AUDIT_IMPORTS = """from app.domain.enums.audit import AuditActionEnum, AuditTargetTypeEnum"""
    
    TRACER_DECLARATION = """
tracer = trace.get_tracer(__name__)"""
    
    def __init__(self, file_path: Path):
        self.file_path = file_path
        self.content = file_path.read_text()
        self.lines = self.content.split('\n')
        
    def has_observability(self) -> bool:
        """Check if file already has observability."""
        return 'import opentelemetry.trace' in self.content
    
    def find_last_import_line(self) -> int:
        """Find the line number of the last import statement."""
        last_import = 0
        for i, line in enumerate(self.lines):
            if line.strip().startswith(('import ', 'from ')):
                last_import = i
        return last_import
    
    def find_class_definition(self) -> Optional[int]:
        """Find the line number of the class definition."""
        for i, line in enumerate(self.lines):
            if re.match(r'^class \w+.*:', line):
                return i
        return None
    
    def find_init_method(self) -> Optional[Tuple[int, int]]:
        """Find the start and end of __init__ method."""
        init_start = None
        init_end = None
        indent_level = None
        
        for i, line in enumerate(self.lines):
            if 'def __init__' in line:
                init_start = i
                # Calculate indent level of the def
                indent_level = len(line) - len(line.lstrip())
                continue
            
            if init_start is not None:
                # Check if we've exited the __init__ method
                if line.strip() and not line.strip().startswith('#'):
                    current_indent = len(line) - len(line.lstrip())
                    if current_indent <= indent_level and line.strip():
                        init_end = i - 1
                        break
        
        if init_start and not init_end:
            init_end = len(self.lines) - 1
            
        return (init_start, init_end) if init_start else None
    
    def add_imports(self) -> None:
        """Add necessary imports for observability."""
        last_import = self.find_last_import_line()
        
        # Add OpenTelemetry imports
        if 'import opentelemetry.trace' not in self.content:
            self.lines.insert(last_import + 1, self.OPENTELEMETRY_IMPORTS)
            last_import += 1
        
        # Add audit imports if not present
        if 'from app.domain.enums.audit import' not in self.content:
            self.lines.insert(last_import + 1, self.AUDIT_IMPORTS)
            last_import += 1
        
        # Add tracer declaration before class
        class_line = self.find_class_definition()
        if class_line and 'tracer = trace.get_tracer' not in self.content:
            self.lines.insert(class_line, self.TRACER_DECLARATION)
            self.lines.insert(class_line, '')
    
    def update_init_signature(self) -> None:
        """Update __init__ to accept logger and audit_logger with typing."""
        init_range = self.find_init_method()
        if not init_range:
            return
        
        init_start, init_end = init_range
        
        # Find the closing parenthesis of __init__
        for i in range(init_start, init_end + 1):
            line = self.lines[i]
            
            # Update logger parameter if it exists without typing
            if 'logger,' in line or 'logger)' in line:
                if 'logger: Any' not in line:
                    self.lines[i] = line.replace('logger,', 'logger: Any,').replace('logger)', 'logger: Any,')
            
            # Add audit_logger if not present and we find the closing paren
            if ')' in line and 'audit_logger' not in ''.join(self.lines[init_start:init_end+1]):
                # Check if this is a write operation (create, update, delete)
                if any(keyword in self.file_path.stem.lower() for keyword in ['create', 'update', 'delete', 'change', 'set', 'bulk', 'activate', 'deactivate', 'restore']):
                    # Add audit_logger parameter
                    indent = ' ' * (len(line) - len(line.lstrip()))
                    if line.strip() == '):':
                        self.lines[i] = f"{indent}audit_logger: Any,\n{line}"
                    else:
                        # Insert before the closing paren
                        self.lines[i] = line.replace(')', 'audit_logger: Any,\n' + indent + ')')
        
        # Add instance variables in __init__ body
        for i in range(init_start, init_end + 1):
            if 'self._logger = logger' in self.lines[i]:
                # Check if audit_logger assignment exists
                if 'self._audit_logger' not in ''.join(self.lines[init_start:init_end+1]):
                    if any(keyword in self.file_path.stem.lower() for keyword in ['create', 'update', 'delete', 'change', 'set', 'bulk', 'activate', 'deactivate', 'restore']):
                        indent = ' ' * (len(self.lines[i]) - len(self.lines[i].lstrip()))
                        self.lines.insert(i + 1, f"{indent}self._audit_logger = audit_logger")
                break
    
    def wrap_execute_with_span(self) -> None:
        """Wrap the execute method with OpenTelemetry span."""
        # Find execute method
        execute_start = None
        for i, line in enumerate(self.lines):
            if re.match(r'\s+async def execute\(', line) or re.match(r'\s+def execute\(', line):
                execute_start = i
                break
        
        if not execute_start:
            return
        
        # Check if already wrapped
        for i in range(execute_start, min(execute_start + 20, len(self.lines))):
            if 'tracer.start_as_current_span' in self.lines[i]:
                return  # Already has span
        
        # Find the docstring end and first actual code line
        in_docstring = False
        first_code_line = None
        indent = None
        
        for i in range(execute_start + 1, len(self.lines)):
            line = self.lines[i]
            
            if '"""' in line or "'''" in line:
                if not in_docstring:
                    in_docstring = True
                else:
                    in_docstring = False
                    continue
            
            if not in_docstring and line.strip() and not line.strip().startswith('#'):
                first_code_line = i
                indent = len(line) - len(line.lstrip())
                break
        
        if not first_code_line:
            return
        
        # Determine span name from file name
        span_name = self.file_path.stem.replace('_', '.')
        
        # Insert span wrapper
        indent_str = ' ' * indent
        span_line = f'{indent_str}with tracer.start_as_current_span("{span_name}") as span:'
        
        self.lines.insert(first_code_line, span_line)
        
        # Indent all following lines in the method
        method_indent = indent
        i = first_code_line + 1
        while i < len(self.lines):
            line = self.lines[i]
            # Stop at next method or class definition
            if line.strip() and not line.strip().startswith('#'):
                current_indent = len(line) - len(line.lstrip())
                if current_indent <= method_indent and ('def ' in line or 'class ' in line):
                    break
            
            # Indent the line if it's not empty
            if line.strip():
                self.lines[i] = '    ' + line
            
            i += 1
    
    def add_span_attributes(self) -> None:
        """Add span.set_attribute calls after span creation."""
        # Find the span creation
        for i, line in enumerate(self.lines):
            if 'tracer.start_as_current_span' in line:
                # Find the next non-empty line after span creation
                indent = len(line) - len(line.lstrip()) + 4
                indent_str = ' ' * indent
                
                # Add basic span attributes (customize based on use case)
                attributes = [
                    f'{indent_str}# Add span attributes here',
                    f'{indent_str}# span.set_attribute("key", value)',
                ]
                
                # Insert after the span line
                for j, attr in enumerate(attributes):
                    self.lines.insert(i + 1 + j, attr)
                break
    
    def add_error_handling(self) -> None:
        """Add try-except with span status setting."""
        # This is complex and would need careful analysis of existing code structure
        # For now, we'll add a comment reminder
        pass
    
    def enhance(self) -> str:
        """Apply all enhancements and return the modified content."""
        if self.has_observability():
            print(f"⚠️  {self.file_path.name} already has observability")
            return self.content
        
        print(f"✨ Enhancing {self.file_path.name}...")
        
        # Apply enhancements
        self.add_imports()
        self.update_init_signature()
        self.wrap_execute_with_span()
        self.add_span_attributes()
        
        return '\n'.join(self.lines)
    
    def save(self, backup: bool = True) -> None:
        """Save the enhanced content."""
        if backup:
            backup_path = self.file_path.with_suffix('.py.bak')
            backup_path.write_text(self.content)
            print(f"📦 Backup saved to {backup_path}")
        
        enhanced_content = self.enhance()
        self.file_path.write_text(enhanced_content)
        print(f"✅ Enhanced {self.file_path}")


def process_file(file_path: Path, backup: bool = True) -> None:
    """Process a single file."""
    if not file_path.exists():
        print(f"❌ File not found: {file_path}")
        return
    
    if not file_path.suffix == '.py':
        print(f"⚠️  Skipping non-Python file: {file_path}")
        return
    
    enhancer = ObservabilityEnhancer(file_path)
    enhancer.save(backup=backup)


def process_directory(directory: Path, backup: bool = True) -> None:
    """Process all Python files in a directory."""
    use_case_files = list(directory.rglob('use_cases/*.py'))
    use_case_files = [f for f in use_case_files if f.name != '__init__.py']
    
    print(f"\n🔍 Found {len(use_case_files)} use case files\n")
    
    for file_path in use_case_files:
        try:
            process_file(file_path, backup=backup)
        except Exception as e:
            print(f"❌ Error processing {file_path}: {e}")
    
    print(f"\n✨ Processed {len(use_case_files)} files")


def main():
    """Main entry point."""
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python add_observability.py <file_path>")
        print("  python add_observability.py --batch <directory>")
        sys.exit(1)
    
    if sys.argv[1] == '--batch':
        if len(sys.argv) < 3:
            print("❌ Please provide a directory path")
            sys.exit(1)
        directory = Path(sys.argv[2])
        process_directory(directory)
    else:
        file_path = Path(sys.argv[1])
        process_file(file_path)


if __name__ == '__main__':
    main()
