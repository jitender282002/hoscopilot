# Analytics & Dashboard: Which Tables Are Used for What

**Document purpose:** This reference describes which database tables (and views) the Acuron analytics backend uses for each dashboard section and API. You can share it with your client or use it for integration and data governance.

**Last updated:** February 2026

---

## 1. Overview

The analytics dashboard and APIs read from **Aprima**-synced tables (and two views we create). The main data source for financial metrics is the **`aprima_charge_analysis`** view, which is built from `aprima_visit_procedure`, `aprima_visit`, and `aprima_list_procedure`. Other tables are used for visits, appointments, denials, provider/patient names, and report metadata.

| Category | Tables / views | Used for |
|----------|----------------|----------|
| **Financial & charges** | `aprima_charge_analysis` (view), `aprima_visit_procedure`, `aprima_visit`, `aprima_list_procedure` | KPIs, Unbilled, Denial, Financial Summarization, Provider Performance, AR Ageing, Custom Reports |
| **Visits & recall** | `aprima_visit`, `aprima_patient` | Total Visits (KPI), patient recall metrics |
| **Appointments** | `aprima_appointment`, `aprima_list_appointment_status`, `aprima_list_appointment_type` | Appointment list API (status/type names), forecast, chatbot |
| **Unbilled / waiting list** | `aprima_charge_analysis`, `aprima_waiting_list_details` | Unbilled Claim Summary charts, waiting list by provider |
| **Denial (HL7)** | `aprima_charge_analysis`, `aprima_hl7_message`, `aprima_hl7_partner` | Denial Analytics (trend, reasons, HL7) |
| **Names / labels** | `aprima_provider`, `aprima_person`, `aprima_list_service_site` | Provider name, patient name, service site name in APIs and reports |
| **Report metadata** | `aprima_report_lists` (view) | Financial Summarization report list (optional) |

---

## 2. Dashboard section → Tables and APIs

### 2.1 Key Performance Indicators (KPIs)

| KPI metric | Table(s) used | What we read |
|------------|----------------|--------------|
| **Total Charges** | `aprima_charge_analysis` | Sum of `procedure_charge` in the selected date range |
| **Total Payments** | `aprima_charge_analysis` | Sum of `insurance_payment` + `patient_payment` |
| **Total Adjustments** | `aprima_charge_analysis` | Sum of `insurance_adjustment` + `patient_adjustment` |
| **Total AR Balance** | `aprima_charge_analysis` | Sum of `total_balance` |
| **Total Visits** | `aprima_visit` | Count of rows (by `visitdate` in date range) |
| **GCR %** | `aprima_charge_analysis` | (Total payments / Total charges) × 100 |
| **90+ AR %** | `aprima_charge_analysis` | Share of AR balance older than 90 days (by `service_date_start`) |
| **Insurance Days in AR** | `aprima_charge_analysis` | Age of receivables (insurance balance) |
| **Denial Rate** | `aprima_charge_analysis` | Adjustments as a share of charges |
| **Patient recall** (if shown) | `aprima_patient` | Counts by `personuid`, `provideruid`, `lastmodifieddate` |

- **API:** `GET /analytics/kpis`  
- **Note:** `aprima_charge_analysis` is a **view** created from `aprima_visit_procedure`, `aprima_visit`, and `aprima_list_procedure`. If the view is missing, run: `docker compose exec app python /app/scripts/run_aprima_views_from_env.py`

---

### 2.2 Unbilled Claim Summary

| Chart | Table(s) used | What we read |
|-------|----------------|--------------|
| **Provider vs Charts Open** | `aprima_charge_analysis` | Count of distinct superbills where `superbill_status_name` is not “Complete” (grouped by month) |
| **Provider vs Ready to Bill** | `aprima_charge_analysis` | Count where status is like “office review”, “pending”, or “review” (grouped by month) |
| **Provider vs Average Lag** | `aprima_charge_analysis` | Average of (`posting_date` − `service_date_start`) in days (grouped by month) |
| **Waiting list by provider** (if used) | `aprima_waiting_list_details` | Count by `provideruid`; provider label from `aprima_provider` when available |

- **API:** `GET /analytics/unbilled-claims-summary`

---

### 2.3 Denial Analytics

| Chart / section | Table(s) used | What we read |
|------------------|----------------|--------------|
| **Denial Trend** | `aprima_charge_analysis` | Adjustments over time (as proxy for denials) |
| **Denial Reasons** | `aprima_charge_analysis` | Breakdown of adjustments (e.g. by category if available) |
| **Denial Insights** | `aprima_charge_analysis` | Derived insights from adjustment/charge data |
| **HL7 / partner data** (if used) | `aprima_hl7_message`, `aprima_hl7_partner` | Message counts and partner info for HL7-related denial context |

- **API:** `GET /analytics/denial-analytics`

---

### 2.4 Financial Summarization

| Chart / section | Table(s) used | What we read |
|------------------|----------------|--------------|
| **Charges over time** | `aprima_charge_analysis` | Sum of `procedure_charge` by month |
| **Payments over time** | `aprima_charge_analysis` | Sum of `insurance_payment` + `patient_payment` by month |
| **Adjustments over time** | `aprima_charge_analysis` | Sum of adjustments by month |
| **AR balance trend** | `aprima_charge_analysis` | Sum of `total_balance` over time |
| **Payments by Payer** | `aprima_charge_analysis` | Group by `payer_name` (when present) |
| **Charges by Payer** | `aprima_charge_analysis` | Group by `payer_name` (when present) |
| **Collection rate by Payer** | `aprima_charge_analysis` | Payments / charges by `payer_name` |
| **Charges by Service Site** | `aprima_charge_analysis` | Group by `service_site`; labels from `aprima_list_service_site` (site name) when available |
| **Payments by Service Site** | `aprima_charge_analysis` | Same as above |
| **Report list metadata** (optional) | `aprima_report_lists` | Category, report name, tablename, status (for dropdown/list in UI) |
| **Payer / financial insights** | `aprima_charge_analysis` | Derived from charges, payments, AR |

- **API:** `GET /analytics/financial-summarization`  
- **Note:** `aprima_report_lists` is a view; it can be built from `accuron_report_lists` if that table exists, or left empty.

---

### 2.5 Provider Performance

| Chart | Table(s) used | What we read |
|-------|----------------|--------------|
| **No. of Visits** | `aprima_charge_analysis` | Count of distinct superbills (visits) per `provider` (UID) |
| **Revenue Per Visit** | `aprima_charge_analysis` | Sum of `procedure_charge` / visit count per provider |
| **GCR %** | `aprima_charge_analysis` | (Payments / charges) × 100 per provider |
| **Provider label** | `aprima_provider` | Resolves provider UID to display name (e.g. “Dr. Smith”) |

- **API:** `GET /analytics/provider-performance`

---

### 2.6 AR Ageing

| Chart | Table(s) used | What we read |
|-------|----------------|--------------|
| **Insurance Ageing** | `aprima_charge_analysis` | Insurance-side AR (e.g. charge − insurance_payment − insurance_adjustment) by month |
| **Patient Ageing** | `aprima_charge_analysis` | Patient-side AR by month |
| **Average Days in AR** | `aprima_charge_analysis` | Average age (e.g. current date − `service_date_start`) by month |

- **API:** `GET /analytics/ar-ageing`

---

### 2.7 Custom Reports

| Purpose | Table(s) used | What we read |
|---------|----------------|--------------|
| **Report data** | `aprima_charge_analysis` | Columns selected by the user (e.g. provider, patient_id, service_site, procedure_charge, service_date_start) |
| **Provider name** (optional) | `aprima_provider` | When “provider” is selected, we add a “Provider Name” column |
| **Patient name** (optional) | `aprima_person` | When “patient_id” is selected, we add a “Patient Name” column |
| **Service site name** (optional) | `aprima_list_service_site` | When “service_site” is selected, we add a “Service Site Name” column |

- **API:** Custom report generation endpoints (e.g. ad-hoc or saved report execution)

---

### 2.8 Appointment List

| Purpose | Table(s) used | What we read |
|---------|----------------|--------------|
| **Appointment rows** | `aprima_appointment` | appointmentuid, startdatetime, enddatetime, provideruid, patientuid, servicesiteuid, appointmentstatusuid, appointmenttypeuid |
| **Status name** | `aprima_list_appointment_status` | Resolves `appointmentstatusuid` to display name (e.g. “Scheduled”, “Exam Room 2”) |
| **Type name** | `aprima_list_appointment_type` | Resolves `appointmenttypeuid` to display name (e.g. “EMG CONSULTATION”) |

- **API:** `GET /analytics/appointments` (optional filters: start_date, end_date, limit)

---

## 3. Views we create (not native DB tables)

These two objects are **created by the backend** (via a one-time or periodic script). They are required or optional for the sections above.

| View name | Source tables | Purpose |
|-----------|----------------|--------|
| **aprima_charge_analysis** | `aprima_visit_procedure` + `aprima_visit` + `aprima_list_procedure` | Single place for charge-level data with columns expected by KPIs, Unbilled, Denial, Financial Summarization, Provider Performance, AR Ageing, and Custom Reports. Includes procedure_charge (from list_procedure cost × unit); payment/balance columns may be 0 if not in source data. |
| **aprima_report_lists** | `accuron_report_lists` (if present) or empty | Report metadata (category, report name, tablename, status) for Financial Summarization UI. Optional; if the table is missing, the view is created empty. |

**How to create/update the views:**

```bash
docker compose exec app python /app/scripts/run_aprima_views_from_env.py
```

Or run the SQL script against your database:

```bash
psql "$DATABASE_URL" -f docs/scripts/create_aprima_views.sql
```

---

## 4. Full table list: used for analytics

| Table or view | Type | Used for (summary) |
|---------------|------|---------------------|
| **aprima_charge_analysis** | View (we create) | KPIs, Unbilled, Denial, Financial Summarization, Provider Performance, AR Ageing, Custom Reports |
| **aprima_report_lists** | View (we create) | Financial Summarization – report list metadata |
| **aprima_visit** | Table | KPIs (Total Visits), source for charge_analysis view |
| **aprima_visit_procedure** | Table | Source for charge_analysis view |
| **aprima_list_procedure** | Table | Source for charge_analysis (procedure_charge) |
| **aprima_appointment** | Table | Appointment list API, forecast, chatbot |
| **aprima_list_appointment_status** | Table | Appointment list – status name |
| **aprima_list_appointment_type** | Table | Appointment list – type name |
| **aprima_list_service_site** | Table | Service site names (Financial Summarization, Custom Reports) |
| **aprima_waiting_list_details** | Table | Unbilled – waiting list by provider |
| **aprima_patient** | Table | KPIs – patient recall metrics |
| **aprima_hl7_message** | Table | Denial Analytics – HL7 message data |
| **aprima_hl7_partner** | Table | Denial Analytics – HL7 partner data |
| **aprima_provider** | Table | Provider name (Provider Performance, Unbilled, Custom Reports) |
| **aprima_person** | Table | Patient/person name (Custom Reports) |
| **aprima_visit_diagnosis** | Table | Visit-level diagnosis (model present; ready for future use) |

---

## 5. API endpoints summary

| API path | Main table(s) | Dashboard section |
|----------|----------------|-------------------|
| `GET /analytics/kpis` | aprima_charge_analysis, aprima_visit, aprima_patient | Key Performance Indicators |
| `GET /analytics/unbilled-claims-summary` | aprima_charge_analysis, aprima_waiting_list_details, aprima_provider | Unbilled Claim Summary |
| `GET /analytics/denial-analytics` | aprima_charge_analysis, aprima_hl7_message, aprima_hl7_partner | Denial Analytics |
| `GET /analytics/financial-summarization` | aprima_charge_analysis, aprima_list_service_site, aprima_report_lists | Financial Summarization |
| `GET /analytics/provider-performance` | aprima_charge_analysis, aprima_provider | Provider Performance |
| `GET /analytics/ar-ageing` | aprima_charge_analysis | AR Ageing |
| `GET /analytics/appointments` | aprima_appointment, aprima_list_appointment_status, aprima_list_appointment_type | Appointment list (e.g. for a future “Appointments” section or chat) |
| Custom report endpoints | aprima_charge_analysis, aprima_provider, aprima_person, aprima_list_service_site | Custom Reports |

---

## 6. Quick reference: one-page table

| Dashboard / feature | Tables used | Notes |
|---------------------|-------------|--------|
| **KPIs** | aprima_charge_analysis, aprima_visit, aprima_patient | Total Visits from aprima_visit; rest from charge_analysis |
| **Unbilled Claim Summary** | aprima_charge_analysis, aprima_waiting_list_details, aprima_provider | Provider names from aprima_provider |
| **Denial Analytics** | aprima_charge_analysis, aprima_hl7_message, aprima_hl7_partner | |
| **Financial Summarization** | aprima_charge_analysis, aprima_list_service_site, aprima_report_lists | Site names from aprima_list_service_site |
| **Provider Performance** | aprima_charge_analysis, aprima_provider | Provider names from aprima_provider |
| **AR Ageing** | aprima_charge_analysis | |
| **Custom Reports** | aprima_charge_analysis, aprima_provider, aprima_person, aprima_list_service_site | Optional name columns when UIDs selected |
| **Appointment list** | aprima_appointment, aprima_list_appointment_status, aprima_list_appointment_type | Status/type names from list tables |

---

*This document is intended for client communication and integration reference. For internal implementation details, see also: `docs/APRIMA_TABLES_USAGE.md`, `docs/APRIMA_DASHBOARD_TABLE_MAPPING.md`, and `docs/scripts/create_aprima_views.sql`.*
