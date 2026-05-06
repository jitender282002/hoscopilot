#!/usr/bin/env python3
"""
Compare API endpoints between two git branches and create a mapping of endpoints to payloads.
"""
import ast
import subprocess
import json
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, asdict


@dataclass
class Endpoint:
    method: str
    path: str
    payload: str
    function_name: str
    file_path: str
    
    def key(self) -> Tuple[str, str]:
        """Return a unique key for this endpoint."""
        return (self.method, self.path)


def run_git_show(branch: str, filepath: str) -> Optional[str]:
    """Get file content from a specific git branch."""
    try:
        cmd = ["git", "show", f"{branch}:{filepath}"]
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        return result.stdout
    except subprocess.CalledProcessError:
        return None


def get_router_prefix(tree: ast.AST) -> str:
    """Extract the router prefix from the AST."""
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == 'router':
                    if isinstance(node.value, ast.Call):
                        for keyword in node.value.keywords:
                            if keyword.arg == 'prefix':
                                if isinstance(keyword.value, ast.Constant):
                                    return keyword.value.value
                                elif isinstance(keyword.value, ast.Str):  # Python < 3.8
                                    return keyword.value.s
    return ""


# <-- NEW helper: build a normalized full prefix from base and file router prefix -->
def build_full_prefix(base_prefix: str, file_router_prefix: str) -> str:
    """
    Build normalized full prefix avoiding duplicates like "/api/v1/v1".
    Rules:
     - If file_router_prefix starts with "/api", use it as authoritative.
     - If file_router_prefix is empty, use base_prefix.
     - If file_router_prefix begins with "v1" (or "/v1") and base_prefix already ends with "/v1",
       avoid duplicating the "v1" segment.
     - Always trim trailing slash (unless root).
    """
    base = (base_prefix or "").rstrip("/")
    fp = (file_router_prefix or "").strip()

    if not fp:
        return base or ""

    # If file prefix already contains full api path, use it
    if fp.startswith("/api"):
        return fp.rstrip("/")

    # normalize fp to no-leading-slash for comparisons
    if fp.startswith("/"):
        fp_n = fp[1:]
    else:
        fp_n = fp

    # Avoid duplicating v1 when base already ends with v1
    if fp_n.startswith("v1") and base.endswith("/v1"):
        # remove leading 'v1' from fp_n
        rest = fp_n[2:].lstrip("/")
        if not rest:
            return base
        return f"{base}/{rest}".rstrip("/")

    # general join
    return f"{base}/{fp_n}".rstrip("/")


def extract_type_name(annotation) -> str:
    """Extract type name from an AST annotation node (more robust recursion)."""
    if annotation is None:
        return ""
    # Name: simple identifier
    if isinstance(annotation, ast.Name):
        return annotation.id
    # Attribute: module.Type -> return Type
    if isinstance(annotation, ast.Attribute):
        return annotation.attr if hasattr(annotation, "attr") else ""
    # Subscript: Optional[Type], List[Type], Dict[str, Type], etc.
    if isinstance(annotation, ast.Subscript):
        sub = annotation.slice
        # ast.Index in older versions
        if hasattr(ast, "Index") and isinstance(sub, ast.Index):
            sub = sub.value
        return extract_type_name(sub)
    # Tuple of types
    if isinstance(annotation, ast.Tuple):
        for elt in annotation.elts:
            name = extract_type_name(elt)
            if name:
                return name
        return ""
    # Constant / Str (py<3.8 vs 3.8+)
    if isinstance(annotation, ast.Constant):
        return str(annotation.value)
    if isinstance(annotation, ast.Str):
        return annotation.s
    # Call or other complex nodes: try to inspect first arg / func attr
    if isinstance(annotation, ast.Call):
        # e.g., Annotated[Type, ...], try func/args
        if annotation.args:
            return extract_type_name(annotation.args[0])
        if isinstance(annotation.func, ast.Attribute):
            return annotation.func.attr
        if isinstance(annotation.func, ast.Name):
            return annotation.func.id
    return ""


def get_payload_from_function(node: ast.FunctionDef) -> str:
    """Extract the payload type from a function definition."""
    # Common parameter names to ignore
    ignore_params = {'self', 'request', 'response', 'background_tasks', 'current_user', 
                     'current_admin', 'use_case', 'created_by', 'updated_by', 'deleted_by',
                     'actor_id', 'current_org', 'get_use_case', 'create_use_case',
                     'update_use_case', 'delete_use_case', 'list_use_case', 'search_use_case',
                     'activate_use_case', 'deactivate_use_case', 'restore_use_case',
                     'get_admin_use_case'}

    # Common types to ignore (not payloads)
    ignore_types = {'int', 'str', 'bool', 'float', 'Request', 'Response', 'Depends', 
                    'Optional', 'List', 'Dict', 'Session', 'CurrentUser', 'AdminEntity',
                    'datetime', 'date', 'time'}

    # consider positional and keyword-only args
    arg_candidates = []
    try:
        arg_candidates.extend(node.args.args)
        arg_candidates.extend(getattr(node.args, "kwonlyargs", []))
    except Exception:
        arg_candidates = node.args.args

    for arg in arg_candidates:
        if arg.arg in ignore_params:
            continue

        # If annotation present, try to extract
        if getattr(arg, "annotation", None):
            type_name = extract_type_name(arg.annotation)
            if type_name and type_name not in ignore_types:
                # Common DTO suffixes
                if any(suffix in type_name for suffix in ['DTO', 'Request', 'Payload', 'Input']):
                    return type_name
                # Custom type (capitalized)
                if type_name and type_name[0].isupper():
                    return type_name

        # Sometimes default value uses Body(..., embed=...) where annotation missing;
        # look into default value for hint: e.g., arg.default as ast.Call with first arg as Name
        if getattr(arg, "default", None):
            default = arg.default
            if isinstance(default, ast.Call) and default.args:
                first = default.args[0]
                inferred = extract_type_name(first)
                if inferred and inferred not in ignore_types:
                    return inferred

    return "None"


def get_endpoints_from_tree(tree: ast.AST, base_prefix: str, file_path: str) -> List[Endpoint]:
    """Extract all endpoints from an AST tree."""
    endpoints = []

    # Get the router prefix defined in the file
    file_router_prefix = get_router_prefix(tree)
    full_prefix = build_full_prefix(base_prefix, file_router_prefix)

    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            # Check decorators for HTTP methods
            for decorator in node.decorator_list:
                if isinstance(decorator, ast.Call):
                    # Check if it's a router method call
                    if isinstance(decorator.func, ast.Attribute):
                        method_name = decorator.func.attr
                        if method_name in ['get', 'post', 'put', 'delete', 'patch']:
                            method = method_name.upper()
                            path = ""

                            # Extract path from decorator arguments
                            if decorator.args:
                                first_arg = decorator.args[0]
                                if isinstance(first_arg, ast.Constant):
                                    path = first_arg.value
                                elif isinstance(first_arg, ast.Str):
                                    path = first_arg.s

                            # Normalize paths and join with full prefix
                            if path in ("/", ""):
                                full_path = full_prefix or "/"
                            else:
                                # ensure no duplicate slashes
                                if full_prefix:
                                    full_path = f"{full_prefix.rstrip('/')}/{path.lstrip('/')}"
                                else:
                                    full_path = f"/{path.lstrip('/')}"
                            # final cleanup: remove trailing slash unless root
                            if full_path.endswith("/") and len(full_path) > 1:
                                full_path = full_path[:-1]

                            # Extract payload
                            payload = get_payload_from_function(node)

                            endpoints.append(Endpoint(
                                method=method,
                                path=full_path,
                                payload=payload,
                                function_name=node.name,
                                file_path=file_path
                            ))

    return endpoints


def analyze_current_branch() -> List[Endpoint]:
    """Analyze endpoints in the current branch."""
    base_dir = "app/presentation/v1"
    endpoints = []
    api_prefix = "/api/v1"
    
    import os
    for root, dirs, files in os.walk(base_dir):
        if "router.py" in files:
            filepath = os.path.join(root, "router.py")
            try:
                with open(filepath, "r") as f:
                    content = f.read()
                
                tree = ast.parse(content)
                file_endpoints = get_endpoints_from_tree(tree, api_prefix, filepath)
                endpoints.extend(file_endpoints)
            except Exception as e:
                print(f"Error parsing {filepath}: {e}")
    
    return endpoints


def analyze_old_branch() -> List[Endpoint]:
    """Analyze endpoints in the old_framework branch."""
    endpoints = []
    branch = "origin/old_framework"
    
    # Based on app/main.py analysis
    routes = [
        {
            "file": "app/routes/admin/auth_route.py",
            "prefix": "/api/v1/admin/auth"
        },
        {
            "file": "app/routes/admin/organizations_route.py",
            "prefix": "/api/v1/admin/organizations"
        }
    ]
    
    for route in routes:
        content = run_git_show(branch, route["file"])
        if content:
            try:
                tree = ast.parse(content)
                file_endpoints = get_endpoints_from_tree(tree, route["prefix"], route["file"])
                endpoints.extend(file_endpoints)
            except Exception as e:
                print(f"Error parsing {route['file']}: {e}")
    
    return endpoints


def generate_comparison_report(current: List[Endpoint], old: List[Endpoint]):
    """Generate a comprehensive comparison report."""
    
    # Create mappings
    current_map = {ep.key(): ep for ep in current}
    old_map = {ep.key(): ep for ep in old}
    
    all_keys = sorted(set(current_map.keys()) | set(old_map.keys()), key=lambda x: (x[1], x[0]))
    
    print("\n" + "="*120)
    print("ENDPOINT COMPARISON REPORT")
    print("="*120)
    print(f"\nCurrent Branch: dev/neeraj/BE")
    print(f"Old Branch: origin/old_framework")
    print(f"\nTotal endpoints in current branch: {len(current)}")
    print(f"Total endpoints in old branch: {len(old)}")
    
    # Categorize endpoints
    matched = []
    new_endpoints = []
    removed_endpoints = []
    changed_payload = []
    
    for key in all_keys:
        method, path = key
        
        if key in current_map and key in old_map:
            old_ep = old_map[key]
            new_ep = current_map[key]
            
            if old_ep.payload != new_ep.payload:
                changed_payload.append((old_ep, new_ep))
            else:
                matched.append(new_ep)
        elif key in current_map:
            new_endpoints.append(current_map[key])
        else:
            removed_endpoints.append(old_map[key])
    
    print(f"\nMatched endpoints (same path & payload): {len(matched)}")
    print(f"New endpoints: {len(new_endpoints)}")
    print(f"Removed endpoints: {len(removed_endpoints)}")
    print(f"Changed payload: {len(changed_payload)}")
    
    # Detailed breakdown
    print("\n" + "="*120)
    print("REMOVED ENDPOINTS (in old_framework, not in current)")
    print("="*120)
    print(f"{'Method':<8} {'Path':<60} {'Payload':<30} {'File':<30}")
    print("-"*120)
    for ep in removed_endpoints:
        print(f"{ep.method:<8} {ep.path:<60} {ep.payload:<30} {ep.file_path:<30}")
    
    print("\n" + "="*120)
    print("NEW ENDPOINTS (in current, not in old_framework)")
    print("="*120)
    print(f"{'Method':<8} {'Path':<60} {'Payload':<30} {'File':<30}")
    print("-"*120)
    for ep in new_endpoints:
        print(f"{ep.method:<8} {ep.path:<60} {ep.payload:<30} {ep.file_path:<30}")
    
    if changed_payload:
        print("\n" + "="*120)
        print("ENDPOINTS WITH CHANGED PAYLOADS")
        print("="*120)
        print(f"{'Method':<8} {'Path':<50} {'Old Payload':<25} {'New Payload':<25}")
        print("-"*120)
        for old_ep, new_ep in changed_payload:
            print(f"{old_ep.method:<8} {old_ep.path:<50} {old_ep.payload:<25} {new_ep.payload:<25}")
    
    # Current branch endpoint mapping
    print("\n" + "="*120)
    print("CURRENT BRANCH - COMPLETE ENDPOINT TO PAYLOAD MAPPING")
    print("="*120)
    print(f"{'Method':<8} {'Path':<60} {'Payload':<30}")
    print("-"*120)
    for ep in sorted(current, key=lambda x: (x.path, x.method)):
        print(f"{ep.method:<8} {ep.path:<60} {ep.payload:<30}")
    
    # Export to JSON
    export_data = {
        "current_branch": "dev/neeraj/BE",
        "old_branch": "origin/old_framework",
        "summary": {
            "total_current": len(current),
            "total_old": len(old),
            "matched": len(matched),
            "new": len(new_endpoints),
            "removed": len(removed_endpoints),
            "changed_payload": len(changed_payload)
        },
        "current_endpoints": [asdict(ep) for ep in current],
        "old_endpoints": [asdict(ep) for ep in old],
        "removed": [asdict(ep) for ep in removed_endpoints],
        "new": [asdict(ep) for ep in new_endpoints],
        "changed_payload": [
            {"old": asdict(old_ep), "new": asdict(new_ep)} 
            for old_ep, new_ep in changed_payload
        ]
    }
    
    with open("endpoint_comparison.json", "w") as f:
        json.dump(export_data, f, indent=2)
    
    print("\n" + "="*120)
    print("✅ Detailed comparison exported to: endpoint_comparison.json")
    print("="*120)


def main():
    print("Analyzing Current Branch (dev/neeraj/BE)...")
    current_endpoints = analyze_current_branch()
    
    print(f"Analyzing Old Branch (origin/old_framework)...")
    old_endpoints = analyze_old_branch()
    
    generate_comparison_report(current_endpoints, old_endpoints)


if __name__ == "__main__":
    main()
