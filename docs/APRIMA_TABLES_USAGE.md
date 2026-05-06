# Aprima tables: what the app uses vs what’s in the DB

The database has **27** objects (tables + views) whose names start with `aprima_`. The app currently uses **13** of them. The rest are in the DB but not referenced by the backend yet — they are available for future features or reporting.

## Quick check (used vs unused)

From project root:

```bash
python scripts/scan_aprima_tables.py --usage
```

Or in Docker:

```bash
docker compose exec app python /app/scripts/scan_aprima_tables.py --usage
```

This prints how many aprima objects are in the DB, how many the app uses, and lists which are used vs not used.

## Used by the app (13)

| Object | Type | Where it’s used |
|--------|------|------------------|
| **aprima_charge_analysis** | View (we create) | KPIs, denial, AR ageing, financial summarization, custom reports, forecast, chatbot |
| **aprima_report_lists** | View (we create) | Financial summarization report metadata |
| **aprima_visit** | Table | KPIs (Total Visits), provider performance, and as source for aprima_charge_analysis |
| **aprima_visit_procedure** | Table | Source for aprima_charge_analysis view |
| **aprima_list_procedure** | Table | Source for aprima_charge_analysis (procedure_charge) |
| **aprima_appointment** | Table | Appointment report, forecast, chatbot |
| **aprima_list_service_site** | Table | Service site API; resolves service_site UID → name in Financial Summarization and Custom Reports |
| **aprima_waiting_list_details** | Table | Unbilled / waiting list |
| **aprima_patient** | Table | KPIs patient recall |
| **aprima_hl7_message** | Table | Denial analytics HL7 |
| **aprima_hl7_partner** | Table | Denial analytics HL7 |
| **aprima_provider** | Table | Provider UID → name in Provider Performance, Unbilled, and Custom Reports |
| **aprima_person** | Table | Patient/person UID → name in Custom Reports (patient_name when patient_id selected) |

So: **11 base tables** + **2 views we create** = 13 objects the app uses.

**Ready to wire when your DB has it:** `aprima_list_appointment_status` for appointment status names in appointment list APIs. Use `resolve_appointment_status_names()` from `app.application.analytics.services`.

## In the DB but not used (~14)

The other aprima_* tables/views in your DB (e.g. 27 − 13 = 14) are **not** referenced by the backend yet. When you run the scan with `--usage`, each unused table is printed with a **suggested use** (e.g. “Appointment status name”, “Payer name for Financial Summarization”).

**Guide for the 14 unused tables:** [docs/APRIMA_UNUSED_TABLES_GUIDE.md](APRIMA_UNUSED_TABLES_GUIDE.md) – lists common unused table names and how to wire them for analytics (payer name, procedure name, appointment status, diagnosis, etc.).

To see the **exact** list and suggested use for your DB, run:

```bash
python scripts/scan_aprima_tables.py --usage
```

Full schema (all columns) for every aprima_* object:

```bash
python scripts/scan_aprima_tables.py
# or with output file:
python scripts/scan_aprima_tables.py -o aprima_schema.txt
```

## Why only 11 and not all 27?

Current analytics and APIs were built to use a small set of tables that cover:

- Visits and procedures (for charges and KPIs)
- Appointments, service sites, waiting list, patient, HL7

The other aprima tables (e.g. providers, directories, other list tables) are available for:

- New APIs or reports
- Enriching existing responses (e.g. join to provider/person names)
- Future product features

To start using another aprima table, add an ORM model (or raw query) and wire it in the relevant use case; see `app/infrastructure/db/models/aprema/` and `scripts/verify_aprima_columns.py` for the pattern.
