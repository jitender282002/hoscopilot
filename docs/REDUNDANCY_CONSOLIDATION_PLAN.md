# Redundancy Consolidation & Merge Plan (canonical mapping)

Purpose
- Map redundant/overlapping modules and provide actionable consolidation recommendations.
- Produce atomic PR steps, owners, priorities and estimated effort to make the repository consistent.

Process (how to use this doc)
1. Review each redundancy group below.
2. Implement the "PR steps" sequentially; create one PR per subtask where possible.
3. Keep compatibility shims that re-export deprecated paths and log deprecation (1 release cycle).
4. Run CI checks: generate_codebase_report.py, project_status_scan.py, secret-scan, ruff, mypy, pytest.

Canonical naming rules (applied globally)
- Packages: plural (e.g., org_users, audit_logs, notification_rules).
- Model files / classes: singular (e.g., org_user.py, audit_log.py).
- Domain interfaces: app/domain/{feature}/interfaces.py
- Use cases: app/application/{feature}/use_cases/
- Infra implementations: app/infrastructure/{feature}/
- Presentation: app/presentation/v1/{feature}/router.py, dependencies.py, schemas

Redundancy map (old names → canonical target + action)
- admin_users, users
  - Canonical: app/domain/admin_users (package) + app/infrastructure/db/models/admin_user.py (model)
  - Action: Keep admin_users; remove generic users package. Add compatibility shim app/users -> re-export admin_users (deprecation).
  - Priority: High. Owner: App lead.
  - PR steps: (1) add shim (2) update imports in codebase (3) run tests.

- ai_agent_logs, ai_agent_log
  - Canonical: app/domain/ai_agent_logs + model ai_agent_log.py
  - Action: Consolidate package; unify naming; update imports.
  - Priority: Medium. Owner: Infra lead.
  - PR steps: add shim -> migrate imports -> remove duplicates.

- audit_log, audit_logs, audit_security, audit_security_event
  - Canonical: app/domain/audit_logs (domain events & DTOs) + app/infrastructure/audit_logs (persist)
  - Action: Merge audit_security into audit_logs; move security-specific handlers as audit event types.
  - Priority: High. Owner: Infra lead.
  - PR steps: (1) create canonical domain event class (DomainAuditEvent) (2) rewire audit_security handlers to use canonical event (3) shim old names.

- auth, permission, permissions_catalog
  - Canonical: app/core/auth (auth helpers) and app/bootstrap/permissions_catalog (central permission registry)
  - Action: Move scattered permission definitions to permissions_catalog; reference from features.
  - Priority: High. Owner: Security lead.
  - PR steps: centralize enums/catalog -> update DI registration -> add CI check.

- dashboard_cache
  - Canonical: app/infrastructure/cache/dashboard_cache_service.py + app/application/dashboard_cache use-cases
  - Action: Consolidate implementations into one service; remove duplicates.
  - Priority: Medium. Owner: Platform lead.

- dtos
  - Canonical: app/application/dtos (shared) + feature-local DTOs under app/application/{feature}/dto
  - Action: Move common DTOs to shared location; de-duplicate.
  - Priority: Medium. Owner: App lead.

- ehr_integration, ehr_raw_data, ehr_sync_job
  - Canonical: app/application/ehr_integrations (use-cases) + app/infrastructure/ehr_raw_data (storage) + app/application/ehr_sync_jobs (jobs)
  - Action: Separate raw storage vs integration logic; standardize sync job naming.
  - Priority: High. Owner: Infra/App leads.

- escalation_rule, escalation_rules
  - Canonical: app/domain/escalation_rules + model escalation_rule.py
  - Action: Keep plural package + singular model; harmonize imports.
  - Priority: Medium.

- export_history
  - Canonical: app/application/export_history + infra persistence
  - Action: Consolidate into single feature; remove ad-hoc scripts.
  - Priority: Low.

- integration_job_run, integration_job_runs
  - Canonical: app/application/integration_job_runs (use-cases) + infra model integration_job_run.py
  - Action: Standardize naming and place scheduled runners under application/use_cases.
  - Priority: Medium.

- invitation(s)
  - Canonical: app/application/org_users/invite use-cases + app/infrastructure/invitations repository
  - Action: Keep invitation logic in org_users domain with infra-specific repository.
  - Priority: Medium.

- Notification subsystem (many names)
  - Items: notification_campaign, notification_events, notification_log, notification_preference, notification_queue, notification_recipient, notification_rule(s), notification_settings, notification_template, notifications
  - Canonical:
    - Domain events & types: app/domain/notification_events
    - Rules & evaluator: app/application/notification_rules (rule evaluator + DTOs)
    - Publisher / transport / queue / templates: app/infrastructure/notifications (publisher, queue, template storage)
    - Persistence & logs: app/infrastructure/notification_logs
    - Presentation: app/presentation/v1/notifications
  - Action (critical): Create canonical split and migrate; remove duplicated rule evaluators and event processors.
  - Priority: Critical. Owner: Notification platform lead.
  - PR strategy (nested):
    1. Create canonical directories & compatibility shims (re-export old modules) — PR A.
    2. Move rule evaluator code into app/application/notification_rules and add unit tests — PR B.
    3. Move transport & templates into infra/notifications and wire DI — PR C.
    4. Replace callers to use new evaluator/publisher — PR D.
    5. Remove shims in a later release.

- org_membership(s), org_role(s), org_user(s), organization(s)
  - Canonical: app/domain/{org_memberships, org_roles, org_users, organizations} + infra model files singular
  - Action: Normalize plural packages and singular models; centralize role/membership logic.
  - Priority: High. Owner: App lead.
  - PR steps: add naming linter -> move/rename files with shims -> update imports.

- permission / permissions_catalog (duplicate)
  - See auth above; centralize into permissions_catalog.
  - Priority: High.

- security, security_log(s)
  - Canonical: app/core/security (logic) + app/infrastructure/security_logs (persistence)
  - Action: Move logs to infra; core provides helpers.
  - Priority: High.

- system, system_setting(s)
  - Canonical: app/application/system_settings + app/infrastructure/system_settings persistence
  - Action: Consolidate and standardize naming.
  - Priority: Low.

- use_cases / users (generic)
  - Canonical: use_cases must be under feature-specific application directories.
  - Action: Avoid top-level generic use_cases or users packages. Move to app/application/{feature}/use_cases.
  - Priority: Medium.

Merge & consolidation rules (practical)
- Always add a compatibility shim for the old path that:
  - Re-exports new module/class names.
  - Logs a deprecation warning when imported or first used (prefer logging.warn once).
  - Remains for one release cycle.
- Each consolidation must include:
  - Unit tests for new canonical code.
  - Updated DI registration (app/bootstrap).
  - Updated documentation (docs/ and README).
  - CI check to ensure no remaining imports of deprecated paths before shim removal.
- Use small PRs (one logical change per PR) and require one approver from owner team.

CI / Automation suggestions
- Add a job that runs scripts/generate_codebase_report.py and fails if:
  - A redundant module exists without a shim.
  - Hardcoded secret patterns are found.
- Add a naming linter (pre-commit) to detect plural package vs singular model violations.
- Add a deprecation linter to detect usage of shimmed modules and block removal until migration is complete.

Ownership & timeline (recommended)
- Immediate (0–2 weeks): remove .idea files, add .gitignore entries, add generate_codebase_report & secret-scan CI jobs. Owners: Platform lead, Repo maintainer.
- Short (2–6 weeks): Notifications consolidation (top priority), Audit & Auth consolidation. Owners: Notification lead, Infra lead, Security lead.
- Medium (6–12 weeks): Org & user naming unification, EHR/integration cleanup. Owners: App lead, Infra lead.
- Ongoing: Observability sweep (use templates), DTO unification, CI enforcement. Owners: Platform & App leads.

Deliverables per consolidation (example)
- Migration plan + TODO per feature (small checklist file)
- Compatibility shim code (tiny re-export + deprecation log)
- Unit/integration tests proving behavior unchanged
- Bootstrap/container update and documentation change
- CI job updates (report + secret-scan + naming linter)

If you want I will:
- produce a machine-readable JSON mapping file old->canonical for automated refactoring,
- scaffold a compatibility shim example for one group (notifications or audit),
- or generate the CI job snippet to run generate_codebase_report.py and fail on rules.

