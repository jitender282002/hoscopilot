# Codebase Status — Acuron Backend (snapshot)

Scope
- Generated from current repository structure, scripts and documentation (app/, bootstrap/, scripts/, docs/).
- Focus areas: Containers & DI, Dependencies, Routes & Routers, Use-cases, DTOs, Observability, Security, Maintainability, Next actions.

Summary (high level)
- Architecture: Clean-architecture layout present (domain → application → infrastructure → presentation).
- DI: _provide_use_case pattern widely used; feature containers registered in app/bootstrap/application.py.
- Observability: OpenTelemetry present; templates & generators indicate remaining work.
- Security: JWT/RSA and hybrid auth present; secret-scan heuristics flagged potential issues.
- Repo hygiene: IDE metadata (.idea) present and should be removed.

Overall completion estimate: 72%

Status table with completion % and nested steps

| Area | Status | Completion | Remarks / Risk | Next steps (nested, with completion %) |
|------|--------|-----------:|---------------:|-----------------------------------------|
| Containers & DI | Mature | 85% | ApplicationContainer + many feature containers present; some naming inconsistencies. | 1. Document canonical container names (50%)  <br> 2. Add CI validation for container registration (20%)  <br> 3. Standardize container attribute naming (0%) |
| _provide_use_case pattern | Widely used | 78% | Most dependencies use _provide_use_case; a few modules missing type hints. | 1. Audit dependencies modules (60%)  <br> 2. Standardize type hints & signatures (30%)  <br> 3. Add pre-commit rule (0%) |
| Presentation / Routers | Extensive | 70% | v1 routers in place; legacy routers create duplication. | 1. Add compatibility shim that imports v1 and logs deprecation (30%)  <br> 2. Migrate clients one router at a time (10%)  <br> 3. Remove legacy after 1 release (0%) |
| Use-cases | Implemented | 74% | UseCase classes present; observability applied unevenly. | 1. Run generator (--list-files) to prioritize files (90%)  <br> 2. Apply observability templates to critical use-cases (40%)  <br> 3. PRs with unit tests & auditing (10%) |
| DTOs (Pydantic) | Broad coverage | 80% | Many DTOs; some lack strict configs. | 1. Enforce BaseModel config & strict types (20%)  <br> 2. Add MyPy checks for DTOs (10%)  <br> 3. Migrate lax DTOs in high-risk modules (0%) |
| Observability (OTel) | Partial | 60% | Traces/spans exist but many state-changing use-cases need audit logging. | 1. Generate templates (generate_observability_code.py) (80%)  <br> 2. Apply templates in small PRs (20%)  <br> 3. Enforce trace_id in logs (10%) |
| Logging | Present | 65% | Structured logging used inconsistently. | 1. Create logging helper with required fields (20%)  <br> 2. Migrate routers/usecases incrementally (10%) |
| Security (auth) | Good coverage | 82% | JWT with RSA present; hybrid cookie support optional. | 1. Secret-scan remediation (50%)  <br> 2. Add CI secret-scan (20%)  <br> 3. Verify key rotation process (10%) |
| Secrets & Configuration | Risk | 40% | Heuristic scan found possible hardcoded secrets. | 1. Run dedicated secret scanner (truffleHog/gh-secret-scanner) (30%)  <br> 2. Rotate any leaked keys (0%)  <br> 3. Add CI gating (0%) |
| Tests & CI | Present | 75% | Unit/integration tests exist; enforce coverage thresholds in CI. | 1. Set minimum coverage in CI (30%)  <br> 2. Add tests for DI adapters during refactors (20%) |
| Docs & Plans | Good | 88% | REDUNDANCY_REFACTOR_PLAN.md and READMEs present. | 1. Convert plans to tracked issues (60%)  <br> 2. Assign owners and timelines (30%) |
| Scripts & Automation | Useful | 68% | Multiple observability scripts overlap. | 1. Consolidate into scripts/observability_cli.py (10%)  <br> 2. Keep project_status_scan.py as scan-only (100%) |
| Repo hygiene | Needs action | 20% | .idea workspace file committed. | 1. Remove IDE files from repo (0%)  <br> 2. Update .gitignore (0%)  <br> 3. Create small cleanup PR (0%) |

Top-priority nested workstreams (short plan with percent completions)

1) Secrets remediation (Overall: 30%)
   - Run full secret-scan across history and current tree (10%)
   - Rotate credentials and invalidate leaked tokens (0%)
   - Add pre-commit & CI secret detection (0%)
   - Document secrets policy (20%)

2) Observability completion (Overall: 45%)
   - Run scripts/generate_observability_code.py --list-files and review list (100%)
   - Generate templates for flagged files (80%)
   - Create PRs for top 10 state-changing use-cases (20%)
   - Enforce traces/spans + audit events for create/update/delete flows via PR checklist (0%)

3) Legacy router consolidation (Overall: 20%)
   - Add compatibility shim that imports v1 routers and emits deprecation logs (30%)
   - Create migration checklist for clients and internal callers (0%)
   - Remove legacy router modules after one release cycle (0%)

4) DI & container hygiene (Overall: 40%)
   - Audit containers for naming consistency (60%)
   - Add CI check to fail on mis-registered containers (10%)
   - Update bootstrap documentation and container examples (0%)

5) Repo cleanup (Overall: 5%)
   - Remove .idea/workspace.xml and other IDE artifacts (0%)
   - Update .gitignore and add pre-commit rule to prevent commits of IDE files (10%)

Quick actionable checklist (with nested steps)
- [ ] Add CI job: run scripts/generate_codebase_report.py → upload artifacts (report JSON + MD) (10%)
- [ ] Add CI secret-scan: run project_status_scan.py and fail on "hardcoded_secrets" (0%)
- [ ] Consolidate observability templates into observability_cli and track PRs (20%)
- [ ] Create compatibility shim for legacy routers and begin migration (0%)
- [ ] Remove .idea/* from repository and add to .gitignore (0%)

Appendix — Useful scripts and docs in repo
- scripts/project_status_scan.py — code-quality / observability quick scanner
- scripts/generate_codebase_report.py — AST-based modules report (containers, DTOs, usecases)
- scripts/generate_observability_code.py — templates and file list for adding tracing/audit
- docs/REDUNDANCY_REFACTOR_PLAN.md — consolidation strategy and priorities
- README.md — setup, observability and environment variables reference

Contact / Ownership
- Infra lead: audit, email, events consolidation
- App lead: notification rules, DI updates, router compatibility
- Platform lead: observability scripts and CI integration
- Docs owner: canonical docs and deprecation notice pages

Last update: snapshot derived from repository files and scripts in this commit.
