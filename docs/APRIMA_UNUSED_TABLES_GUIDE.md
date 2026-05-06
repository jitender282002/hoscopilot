# Guide: The other 14 (or so) aprima tables not yet used

When you run `python scripts/scan_aprima_tables.py --usage`, you see **Used by app: 13** and **In DB but not used: 14** (or similar). This doc explains what those unused tables might be and how to use them for analytics.

---

## How to check whether unused tables’ data can be used for analytics

Run the **unused-tables check script**. It connects to your DB and for each unused `aprima_*` table reports:

1. **Row count** – If 0, the table is empty and not useful until populated.
2. **Columns** – So you can see what’s stored (UIDs, names, dates, etc.).
3. **Linkability** – Whether the table has columns we can join to existing analytics (e.g. `provideruid` + `name` → use for provider name resolution).
4. **Sample rows** – One or two rows so you can see real values.
5. **Verdict** – **YES** (data + linkable), **MAYBE** (data but no obvious link, or generic UID+name), or **NO** (empty or not usable).

**Command:**

```bash
python scripts/check_unused_aprima_tables.py
```

Or in Docker:

```bash
docker compose exec app python /app/scripts/check_unused_aprima_tables.py
```

**Optional:** Write the report to a file:

```bash
python scripts/check_unused_aprima_tables.py --output unused_aprima_report.txt
```

Use the **YES** and **MAYBE** tables first: add a model and resolution (or join) as in the “How to wire an unused table” section below, then add the table to `APRIMA_USED_BY_APP` in `scripts/scan_aprima_tables.py`.

---

## How to see your exact list

```bash
python scripts/scan_aprima_tables.py --usage
```

The script prints every `aprima_*` object in your DB and marks it as used or not. The “not used” list is the 14 (or N) tables below.

---

## Common unused tables and suggested use

Use this as a checklist. If your DB has the table, you can wire it as described.

| Table name (typical) | Suggested use for analytics |
|----------------------|-----------------------------|
| **aprima_list_appointment_status** | **Appointment status name** – Join on `appointmentstatusuid` when returning appointment lists (e.g. upcoming appointments API). Helper: `resolve_appointment_status_names()` in `app.application.analytics.services`. Model: `AprimaListAppointmentStatusModel`. |
| **aprima_provider_directory** | Alternative **provider** list (e.g. NPI, type). Use like `aprima_provider` for name/type if your sync uses this instead of or in addition to `aprima_provider`. |
| **aprima_list_payer** / **aprima_payer** / **aprima_insurance** | **Payer name** – Financial summarization “by payer” currently uses `payer_name` from the charge view (often NULL). If you have a payer table with `payeruid` + name, join or resolve so charges/payments by payer show real names. Would require exposing a payer UID in the charge view or in a separate claims table. |
| **aprima_list_diagnosis** | **Diagnosis name** – If custom reports or denial analytics show diagnosis codes, resolve code → name for a `diagnosis_name` column. |
| **aprima_list_procedure** (name/description) | **Procedure name** – We already use this for procedure_charge. If it has a `name` or `description` column, use it in custom reports to add `procedure_name` when `procedure_code` is selected. |
| **aprima_financial_center** / **aprima_list_financial_center** | **Financial center name** – Resolve `financialcenteruid` from visit or service_site to a display name for reports or filters. |
| **aprima_list_medication** / **aprima_immunization_history** | **Medication / immunization** – For clinical or quality reports (e.g. medication adherence, immunization rates). Add a use case that queries these and expose via a dedicated endpoint or report. |
| **aprima_visit_diagnosis** / **aprima_encounter_diagnosis** | **Visit-level diagnosis** – Join to visit for “diagnosis at visit” in custom reports or denial/clinical analytics. |
| **aprima_list_appointment_type** | **Appointment type name** – When returning appointment lists, join on `appointmenttypeuid` to show type name. |
| **aprima_coverage** / **aprima_insurance_plan** | **Insurance/plan name** – For “by payer” or “by plan” analytics if linked to visit/claim. |
| **aprima_*_history** (e.g. **aprima_patient_*_history**) | **Historical / audit** – Use for trend or history APIs (e.g. patient timeline, change history). |
| **aprima_user** / **aprima_list_user** | **User (staff) name** – If any analytics are “by user” or “by entered-by”, resolve user UID to name. |
| **aprima_organization** / **aprima_org** | **Organization/location** – For multi-org or location breakdowns if your schema uses these. |
| **aprima_list_* (other)** | **Any list table** – Most list tables are UID → name/code. Use to resolve a UID to a label wherever that UID appears in analytics (reports, KPIs, breakdowns). |

---

## How to wire an unused table

1. **Add a model** (if not already present) in `app/infrastructure/db/models/aprema/` with `__tablename__` = the real table name and columns that match your DB (run `scan_aprima_tables.py` without `--usage` to see columns).
2. **Add a resolution helper** (if you need UID → name) in `app/application/analytics/services/`, e.g. `resolve_xyz_names(session, uids)` that queries the new model and returns `dict[uid, name]`.
3. **Use it in the right use case** – e.g. in custom reports add an optional `xyz_name` column when `xyz` (UID) is selected; in financial summarization use it for payer or site name; in appointment APIs for status/type name.
4. **Register it as used** – Add the table name to `APRIMA_USED_BY_APP` in `scripts/scan_aprima_tables.py` so the next `--usage` run shows it as used.
5. **Optional** – Add expected columns in `scripts/verify_aprima_columns.py` so you can confirm schema alignment.

---

## Suggested use printed by the scan script

When you run:

```bash
python scripts/scan_aprima_tables.py --usage
```

the script can print a **suggested use** next to each unused table (e.g. “→ Appointment status name; use resolve_appointment_status_names”). That mapping is defined in the script and in this guide.

---

## Summary

- The **14 unused tables** are whatever your DB has that are not in the “Used by app” list.
- Use this guide to map each of those tables to an analytics need (payer name, procedure name, appointment status, etc.) and wire them using the same pattern: model → resolution helper → use case → add to `APRIMA_USED_BY_APP`.
