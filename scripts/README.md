# Observability Automation Scripts

This directory contains scripts to automate the addition of observability features (OpenTelemetry tracing, audit logging, structured logging) to use case files.

## 📁 Scripts

### 1. `add_observability.py`
Automatically enhances Python use case files with observability features.

**Features:**
- ✅ Adds OpenTelemetry imports and tracer
- ✅ Updates `__init__` signatures with `logger` and `audit_logger`
- ✅ Wraps `execute` methods with tracing spans
- ✅ Adds span attributes placeholders
- ✅ Creates backups before modification

**Usage:**
```bash
# Process a single file
python scripts/add_observability.py app/application/admin_users/use_cases/login.py

# Process all files in a directory
python scripts/add_observability.py --batch app/application/admin_users
```

### 2. `generate_observability_code.py`
Generates templates and batch scripts for observability implementation.

**Features:**
- 📋 Lists all files needing observability
- 📝 Generates customized templates for each file type
- 🔨 Creates batch processing scripts
- 🎯 Categorizes use cases (create, update, delete, read, etc.)

**Usage:**
```bash
# List all files needing observability
python scripts/generate_observability_code.py --list-files

# Generate templates for all files
python scripts/generate_observability_code.py --generate-all

# Create a batch processing script
python scripts/generate_observability_code.py --create-batch-script
```

## 🚀 Quick Start

### Option 1: Automated Enhancement (Recommended for bulk processing)

1. **Generate templates** to review the patterns:
   ```bash
   python scripts/generate_observability_code.py --generate-all
   ```
   This creates templates in `observability_templates/` directory.

2. **Create batch script**:
   ```bash
   python scripts/generate_observability_code.py --create-batch-script
   ```

3. **Run batch processing**:
   ```bash
   ./scripts/batch_add_observability.sh
   ```

### Option 2: Manual Enhancement (Recommended for critical files)

For security-critical files, manually review and apply observability:

1. **Generate template** for a specific file:
   ```bash
   python scripts/generate_observability_code.py --generate-all
   # Check observability_templates/<module>/<file>.template.md
   ```

2. **Manually apply** the template to your file

3. **Verify** the changes work correctly

## 📊 Current Status

### Remaining Files: 26

#### Admin Users (14 files) - HIGH PRIORITY 🔴
- update_user_profile.py
- get_user_by_id.py
- bulk_create_users.py
- change_user_role.py
- search_users.py
- view_user_activity_log.py
- audit_log_for_user.py
- generate_password_reset_link.py
- login.py ⚠️ CRITICAL
- soft_delete_user.py
- reset_password.py ⚠️ CRITICAL
- change_user_password.py ⚠️ CRITICAL
- request_password_reset.py ⚠️ CRITICAL

#### Security (7 files) - HIGH PRIORITY 🔴
- auth/authenticate_user.py ⚠️ CRITICAL
- passwords/verify_password.py
- passwords/hash_password.py
- keys/rotate_rsa_keys.py
- tokens/create_access_token.py
- tokens/create_refresh_token.py
- tokens/verify_token.py

#### AI Agent Logs (2 files) - MEDIUM PRIORITY 🟡
- list_logs.py
- create_log.py

#### Others (3 files) - MEDIUM PRIORITY 🟡
- auth/request_password_reset.py
- dashboard_cache/create_cache.py
- audit_security/create_log.py

## 🎯 Observability Patterns

### For CREATE Operations
```python
with tracer.start_as_current_span("module.create") as span:
    span.set_attribute("resource_type", "...")
    
    # Business logic
    
    await self._audit_logger.log_event(
        event_type="resource_created",
        user_id=str(actor_id),
        details={
            "action": AuditActionEnum.CREATE,
            "target_type": AuditTargetTypeEnum.RESOURCE,
            "resource_id": str(resource.id),
        }
    )
    
    span.set_status(trace.Status(trace.StatusCode.OK))
```

### For READ Operations
```python
with tracer.start_as_current_span("module.get") as span:
    span.set_attribute("resource_id", resource_id)
    
    # Business logic
    
    self._logger.info(
        "Resource retrieved",
        extra={"resource_id": resource_id, "trace_id": span.get_span_context().trace_id}
    )
    
    span.set_status(trace.Status(trace.StatusCode.OK))
```

### For UPDATE Operations
```python
with tracer.start_as_current_span("module.update") as span:
    span.set_attribute("resource_id", resource_id)
    
    # Capture old state
    old_value = resource.value
    
    # Business logic
    
    await self._audit_logger.log_event(
        event_type="resource_updated",
        user_id=str(actor_id),
        details={
            "action": AuditActionEnum.UPDATE,
            "target_type": AuditTargetTypeEnum.RESOURCE,
            "resource_id": str(resource_id),
            "old_value": old_value,
            "new_value": resource.value,
        }
    )
    
    span.set_status(trace.Status(trace.StatusCode.OK))
```

## ⚠️ Important Notes

1. **Backup Files**: The script creates `.bak` files before modification
2. **Manual Review**: Always review generated code before committing
3. **Critical Files**: Manually handle authentication and security-related files
4. **Container Updates**: Remember to update DI containers after adding logger/audit_logger parameters
5. **Testing**: Test each enhanced file to ensure it works correctly

## 🔍 Verification

After running the scripts, verify:

```bash
# Check which files still need observability
find app/application -name "*.py" -path "*/use_cases/*" ! -name "__init__.py" -exec grep -L "import opentelemetry.trace" {} \;

# Count remaining files
find app/application -name "*.py" -path "*/use_cases/*" ! -name "__init__.py" -exec grep -L "import opentelemetry.trace" {} \; | wc -l
```

## 📝 Next Steps

1. Run the batch script for non-critical files
2. Manually enhance critical security files (login, authentication, passwords)
3. Update dependency injection containers
4. Run tests to verify functionality
5. Update observability_checklist.md

## 🐛 Troubleshooting

**Issue**: Script fails with syntax error
- **Solution**: Check Python version (requires 3.8+)

**Issue**: File not found
- **Solution**: Run scripts from project root directory

**Issue**: Import errors after enhancement
- **Solution**: Verify all imports are at the top of the file

**Issue**: Container injection errors
- **Solution**: Update the container.py file to inject logger and audit_logger

## 📚 References

- [OpenTelemetry Python Documentation](https://opentelemetry.io/docs/instrumentation/python/)
- [Observability Checklist](../observability_checklist.md)
- [Remaining Work](../remaining_observability_work.md)
