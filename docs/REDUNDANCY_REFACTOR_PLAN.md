# Redundancy Consolidation Plan (admin_users, org_users, organizations, and related overlaps)

Goal
- Remove redundant modules, consolidate responsibilities, and reduce duplicated logic across the codebase (presentation legacy/v1, observability scripts, audit, email, notifications).

Phases (short)
1. Discovery (0.5–1 day)
   - Produce exact duplicate map: run directory-name scan and targeted grep.
   - Tools/commands:
     - python - <<'PY'
       import os,collections
       d=collections.defaultdict(list)
       for root,dirs,files in os.walk('app'):
           for name in dirs: d[name].append(os.path.join(root,name))
       print('\\n'.join([f'{k}:\\n  '+'\\n  '.join(v) for k,v in d.items() if len(v)>1]))
       PY
     - rg "email|audit|notification|legacy|observability" -S app scripts || true
     - vulture . --min-confidence 60

2. Triage & Prioritization (0.5 day)
   - Assign categories: Keep, Merge, Deprecate, Remove.
   - Priority order:
     1. Presentation: legacy -> v1 (High)
     2. Audit modules (High)
     3. Observability scripts (Medium)
     4. Email service consolidation (Medium)
     5. Notifications & events (Medium)
     6. Docs and IDE artifacts cleanup (Low)

3. Design canonical interfaces (0.5–1 day)
   - Define single interfaces/entrypoints for:
     - Audit: domain interfaces + infra impl
     - Email: infra EmailService with templates
     - Events vs Notification rules: routing in infra/events, rule evaluation in app layer
   - Create adapters that log deprecation notices.

4. Implementation (iterative, small PRs; 1–5 days per area)
   - Observability: consolidate scripts into scripts/observability_cli.py (subcommands: scan/generate/apply) and keep project_status_scan.py for scanning only.
   - Audit: centralize DI in app/bootstrap/audit and standardize application/infra split.
   - Email: single infra service at app/infrastructure/email/email_service.py; update callers to use it.
   - Notifications: move rule evaluator to application layer; keep handlers in app/infrastructure/events.
   - Presentation: add compatibility shim for legacy routers that import v1 routes and log deprecation.
   - Remove IDE artifacts and add entries to .gitignore.

5. Testing & validation (ongoing)
   - Add unit tests for adapters and refactored services.
   - Run full test-suite and use vulture + coverage to detect unused code.
   - Smoke-test in staging; monitor metrics and errors post-deploy.

6. Deprecation & removal (after ≥1 release cycle)
   - Remove deprecated modules only after zero consumers and green tests in production/staging.

Checklist for each consolidation PR
- [ ] Small focused change (single responsibility)
- [ ] Add/adjust unit tests
- [ ] Add deprecation log messages (where applicable)
- [ ] Update DI/container registrations
- [ ] Run test-suite and vulture
- [ ] Update docs and README
- [ ] Add changelog entry and link to follow-up removal issue

Quick mapping (recommended canonical targets)
- Presentation legacy -> keep compatibility shim; canonical routers: app/presentation/v1/*
- Observability scripts -> scripts/observability_cli.py (scan/generate/apply); keep project_status_scan.py for scanning
- Audit -> canonical: app/application/audit_logs (app interfaces) + app/infrastructure/audit_logs (impl); merge bootstrap/audit_security into bootstrap/audit
- Email -> canonical: app/infrastructure/email/email_service.py
- Notifications & Events -> canonical: app/infrastructure/events (publisher & handlers) + app/application/notification_rules (evaluator)
- Password reset tokens -> domain: interfaces; infra: implementation only
- Docs -> canonical: docs/ERROR_HANDLING.md (merge summaries)
- IDE files -> remove from VCS; add to .gitignore

Effort estimates (rough)
- Discovery & triage: 0.5–1 day
- Design canonical interfaces: 0.5–1 day
- Observability scripts consolidation: 1–2 days
- Audit consolidation: 2–5 days
- Email consolidation: 1–3 days
- Notifications/events: 2–4 days
- Presentation legacy shim & removal: 1–3 days
- Docs & cleanup: 0.5–1 day

Owners (suggested)
- Infra lead: audit, email, events
- App lead: notification rules, adapters, DI updates
- Platform lead: observability scripts and CI
- Docs owner: merge docs and update READMEs
- QA: integration and staging validation

Safety mitigations
- Keep changes small, behind compatibility shims or feature flags where possible.
- Validate each change with unit + integration tests.
- Monitor staging and add rollback plan.

Follow-ups I can produce (pick one)
- Consolidation PR template + checklist file
- Observability CLI starter (scripts/observability_cli.py)
- Example compatibility shim for legacy -> v1 router
- Exact duplicate-directory report (script output)

## Singular/Plural Redundancy Audit

Goal
- Identify inconsistent use of singular vs plural across packages, modules, models and services and recommend a consistent convention.

Findings (examples)
- Directories (plural) vs models/files (singular)
  - app/domain/admin_users/  ← plural package
  - app/infrastructure/db/models/admin_user.py  ← singular model file
- Paired module names differing only by pluralization
  - audit_logs  ↔  audit_log (check occurrences of both)
  - ai_agent_logs  ↔  ai_agent_log
  - password_reset_tokens  ↔  password_reset_token
  - notification_rules  ↔  notification_rule
  - org_users  ↔  org_user
  - org_memberships  ↔  org_membership
  - org_roles  ↔  org_role
- Presentation: v1 vs legacy routers sometimes reference singular resources and plural packages; confirm router imports match package names.

Recommendation (canonical naming)
- Packages / feature modules: use plural nouns (domain and application packages)
  - e.g., app/domain/admin_users/, app/application/org_users/
- Entity model files: use singular filenames for entity models and classes
  - e.g., app/infrastructure/db/models/admin_user.py  (class AdminUser)
- Services and domain classes: use singular or descriptive names for classes, plural for collections
  - e.g., class AuditLogger / module audit_logs
- Routers & APIs: keep plural for resource collections and singular for single-resource endpoints in route paths
  - e.g., /org-users (collection), /org-users/{id} (single)

Actionable steps
1. Run detection scripts to list mismatches:
   - Find directories and similarly named files:
     python - <<'PY'
     import os,collections
     d=collections.defaultdict(list)
     for root,dirs,files in os.walk('app'):
         for name in dirs: d[name].append(os.path.join(root,name))
     for k,v in d.items():
         if len(v)>1:
             print(f"{k}:")
             for p in v: print('  ',p)
     PY
   - Grep for singular vs plural file matches:
     rg -n --hidden --glob '!node_modules' --glob '!.git' -S --regexp 'audit_log|audit_logs|org_user|org_users|admin_user|admin_users|notification_rule|notification_rules' || true

2. For each redundancy, choose canonical target per recommendations, implement adapters/deprecation warnings:
   - e.g., keep package admin_users (plural) and model admin_user.py (singular); ensure imports use canonical paths.
3. Update CI checks to warn on non-conforming names (pre-commit hook or ruff rule).
4. Apply changes in focused PRs (one feature area per PR), run tests and vulture to confirm no unused code.

Quick enforcement snippet (CI)
- Simple check to warn on files that are plural in both package and entity filename (optional rule):
  python - <<'PY'
  import os
  issues=[]
  for dirpath,_,files in os.walk('app/infrastructure/db/models'):
      for f in files:
          name=os.path.splitext(f)[0]
          if name.endswith('s'):
              issues.append(os.path.join(dirpath,f))
  print('\\n'.join(issues) or 'No plural model filenames found.')
  PY

## Redundant Module Map

Goal
- Provide a prioritized mapping of redundant/overlapping modules to canonical targets with recommended actions and owners.

Format: Group | Example Paths | Canonical Target | Priority | Recommended Action | Owner

- Presentation: legacy vs v1  
  - Example Paths: app/presentation/legacy/*, app/presentation/v1/*  
  - Canonical Target: app/presentation/v1/*  
  - Priority: High  
  - Action: Add compatibility shim in legacy that imports v1 routers; deprecate legacy; migrate clients.  
  - Owner: App lead (presentation)

- Observability scripts (overlap)  
  - Example Paths: scripts/add_observability.py, scripts/generate_observability_code.py, scripts/project_status_scan.py  
  - Canonical Target: scripts/observability_cli.py (scan/generate/apply) + scripts/project_status_scan.py (scan-only)  
  - Priority: Medium  
  - Action: Consolidate logic into CLI with subcommands; keep scan script separate.  
  - Owner: Platform lead

- Audit modules split (bootstrap/app/infra overlap)  
  - Example Paths: app/bootstrap/audit_security, app/application/audit_logs, app/infrastructure/audit_logs  
  - Canonical Target: app/application/audit_logs (interfaces) + app/infrastructure/audit_logs (impl) + app/bootstrap/audit (DI/config)  
  - Priority: High  
  - Action: Merge bootstrap/audit_security into bootstrap/audit; unify DI and config; remove duplicate implementations.  
  - Owner: Infra lead

- Email implementations (multiple senders/factories)  
  - Example Paths: app/infrastructure/email/*, scattered send/email helper functions in app/application/*  
  - Canonical Target: app/infrastructure/email/email_service.py  
  - Priority: Medium  
  - Action: Create single EmailService with templating and retries; refactor callers to use service via DI.  
  - Owner: Infra lead

- Notifications vs Events (rule eval duplication)  
  - Example Paths: app/infrastructure/notification_rules, app/infrastructure/events, app/application/notification_rules  
  - Canonical Target: app/infrastructure/events (publisher & handlers) + app/application/notification_rules (evaluator)  
  - Priority: Medium  
  - Action: Move evaluation logic into application layer; keep infra for transport/handlers.  
  - Owner: App lead / Infra lead

- Password reset tokens (layer duplication)  
  - Example Paths: app/domain/password_reset_tokens, app/infrastructure/password_reset_tokens, app/bootstrap/password_reset_tokens  
  - Canonical Target: domain: interfaces, infra: implementation, bootstrap: DI registration  
  - Priority: Low  
  - Action: Ensure domain contains only interfaces/types; consolidate helpers into infra.  
  - Owner: App lead

- AI agent logs and model naming (plural vs singular)  
  - Example Paths: app/domain/ai_agent_logs, app/infrastructure/db/models/ai_agent_log.py  
  - Canonical Target: app/domain/ai_agent_logs (package) + model file ai_agent_log.py (singular)  
  - Priority: Low  
  - Action: Keep package plural, model filename singular; fix imports where inconsistent.  
  - Owner: Infra lead

- Admin / Org users (naming & duplicate utilities)  
  - Example Paths: app/domain/admin_users, app/infrastructure/db/models/admin_user.py, app/domain/org_users, etc.  
  - Canonical Target: packages plural (admin_users, org_users); entity model files singular (admin_user.py, org_user.py)  
  - Priority: Medium  
  - Action: Standardize naming and update CI checks; add adapters where imports vary.  
  - Owner: App lead

- Docs duplicates  
  - Example Paths: docs/ERROR_HANDLING_SUMMARY.md, docs/ERROR_HANDLING.md  
  - Canonical Target: docs/ERROR_HANDLING.md  
  - Priority: Low  
  - Action: Merge summaries, keep one canonical doc and archive the other.  
  - Owner: Docs owner

- IDE artifacts in VCS  
  - Example Paths: .idea/*, workspace.xml  
  - Canonical Target: not versioned (add to .gitignore)  
  - Priority: High  
  - Action: Remove IDE files from repo, add entries to .gitignore, preserve minimal project config if required.  
  - Owner: Platform lead / Repo maintainer

Notes
- For each group create a small PR that:
  1. Adds compatibility adapters/shims and deprecation logging.
  2. Updates DI and tests.
  3. Runs full test-suite + vulture to ensure no regressions.
- Add CI check (optional) to surface new duplicates or non-conforming names.

Detection commands
- Directory-name duplicates:
  python - <<'PY'
  import os,collections
  d=collections.defaultdict(list)
  for root,dirs,files in os.walk('app'):
      for name in dirs: d[name].append(os.path.join(root,name))
  for k,v in sorted(d.items()):
      if len(v)>1:
          print(f"{k}:")
          for p in v: print('  ',p)
  PY

- Grep for common pairs:
  rg -n --hidden --glob '!node_modules' -S "audit_log|audit_logs|org_user|org_users|admin_user|admin_users|notification_rule|notification_rules|password_reset_token|password_reset_tokens" || true
