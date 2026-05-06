# Schema comparison: legacy charge_analysis_accuron vs aprima_charge_analysis (aprima_* only)

The API expects **aprima_charge_analysis** with the same column names as the old **charge_analysis_accuron** table. This doc maps each column to the aprima_* source (or 0/NULL when no source exists).

## Column mapping (old table → aprima view source)

| Old table (charge_analysis_accuron) | Type    | aprima_charge_analysis view source (aprima_* only) |
|------------------------------------|--------|----------------------------------------------------|
| **superbill_id**                   | bigint | Generated: `hashtext(vp.visituid \|\| '|' \|\| vp.visitprocedureuid)::bigint` (aprima_visit_procedure) |
| **procedure_code**                 | text   | `vp.code` (aprima_visit_procedure) |
| **display_order**                  | bigint | `vp.displayorder` (aprima_visit_procedure) |
| **provider**                       | text   | `v.provideruid` (aprima_visit) |
| **payer_name**                    | text   | No column in aprima_* → **NULL** |
| **plan_name**                     | text   | No column in aprima_* → **NULL** |
| **patient_id**                    | text   | `v.patientuid` (aprima_visit) |
| **patient_name**                  | text   | No column in aprima_* → **NULL** |
| **patient_program**               | double | No column in aprima_* → **NULL** |
| **service_date_start**           | timestamp | `v.visitdate` or `v.lastmodifieddate` or `vp.lastmodifieddate` (parsed via _aprima_safe_timestamp) |
| **superbill_status_name**        | text   | No column in aprima_* → **NULL** |
| **service_site**                 | text   | `v.servicesiteuid` (aprima_visit) |
| **modifier**                      | text   | No column in aprima_* → **NULL** |
| **diagnosis_code**               | text   | No column in aprima_* → **NULL** |
| **diagnosis_pointer**            | text   | No column in aprima_* → **NULL** |
| **procedure_group**              | text   | No column in aprima_* → **NULL** |
| **account_type**                 | text   | No column in aprima_* → **NULL** |
| **procedure_charge**             | bigint | **aprima_list_procedure**: `lp.cost` or `lp.purchasedservicecharge` (parsed via _aprima_parse_currency) × `vp.unit` |
| **posting_date**                 | timestamp | `vp.lastmodifieddate` (aprima_visit_procedure, parsed) |
| **insurance_payment**           | double | No column in aprima_* → **0** |
| **patient_payment**             | double | No column in aprima_* → **0** |
| **insurance_adjustment**        | double | No column in aprima_* → **0** |
| **patient_adjustment**          | double | No column in aprima_* → **0** |
| **insurance_balance**            | double | No column in aprima_* → **0** |
| **patient_balance**              | double | No column in aprima_* → **0** |
| **total_balance**                | double | No column in aprima_* → **0** |
| **is_batch_closed**             | bigint | No column in aprima_* → **NULL** |

## Source tables for the view (aprima only)

- **aprima_visit_procedure** (vp): visituid, procedureuid, code, displayorder, unit, lastmodifieddate, …
- **aprima_visit** (v): visituid, visitdate, patientuid, provideruid, servicesiteuid, lastmodifieddate, …
- **aprima_list_procedure** (lp): procedureuid, code, cost, purchasedservicecharge (LEFT JOIN on procedureuid)

Join: `vp` JOIN `v` ON v.visituid = vp.visituid, LEFT JOIN `lp` ON lp.procedureuid = vp.procedureuid.

## What works with aprima_* only

- **Total Charges**: yes (from lp.cost / lp.purchasedservicecharge).
- **Total Visits**: from **aprima_visit** (separate table), not from this view.
- **Total Payments, Total Adjustments, Total AR Balance, GCR, 90+ AR %, Insurance Days in AR, Denial Rate**: no – aprima_* has no payment/balance/adjustment columns, so these stay 0 when using aprima-only view.

## How to use aprima-only view (no legacy table)

```bash
docker compose exec app python /app/scripts/run_aprima_views_from_env.py
```

That runs `docs/scripts/create_aprima_views.sql`, which builds **aprima_charge_analysis** only from aprima_visit_procedure + aprima_visit + aprima_list_procedure. Same column names and types as the old table; payment/balance columns are 0.

To use the legacy table again (real payments/balances but old data):  
`psql "$DATABASE_URL" -f docs/scripts/create_aprima_views_from_legacy.sql`

---

## Other APIs: old/expected names → aprima table columns

These APIs were updated to use only aprima tables; ORM and queries use the column names below.

| API / model | Old / legacy column names | aprima table | aprima columns used |
|-------------|---------------------------|--------------|----------------------|
| **Appointment report** | payer_name, plan_member_id, appointment_status, … | aprima_appointment | appointmentuid, startdatetime, enddatetime, appointmentstatusuid, provideruid, patientuid, servicesiteuid, lastmodifieddate |
| **Service site** | service_site_name, service_site_type, address_1, … | aprima_list_service_site | servicesiteuid, externalid, name, address, phone1, phone2, primarycontact, financialcenteruid, servicesitetypeuid |
| **Waiting list** | provider, appointment_date, patient_name, status | aprima_waiting_list_details | waitinglistdetailuid, provideruid, startdatetime, patientuid, appointmentuid |
| **Denial / HL7** | hl_7_message_partner, message_type, messages_processed | aprima_hl7_message | hl7partnermessageuid (aliased), status (as message_type), 1 (as messages_processed) |
| **Report lists** | category, report_name, tablename, status, notes | aprima_report_lists (view) | From accuron_report_lists when present; else empty view. Same column names. |
