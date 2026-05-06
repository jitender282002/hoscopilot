-- =============================================================================
-- Create views so analytics API works with your existing aprima_* tables
-- Run this against your database (e.g. psql $DATABASE_URL -f docs/scripts/create_aprima_views.sql)
-- Based on schema from scripts/scan_aprima_tables.py
-- =============================================================================

-- Helper: parse text date (tries ISO first, then common formats; returns NULL on failure)
CREATE OR REPLACE FUNCTION _aprima_safe_timestamp(t text)
RETURNS timestamp AS $$
DECLARE
  s text;
BEGIN
  s := trim(t);
  IF s = '' OR s IS NULL THEN RETURN NULL; END IF;
  BEGIN
    RETURN s::timestamp;  -- ISO: YYYY-MM-DD or YYYY-MM-DD HH24:MI:SS
  EXCEPTION WHEN OTHERS THEN NULL;
  END;
  BEGIN
    RETURN to_timestamp(s, 'MM/DD/YYYY HH24:MI:SS');
  EXCEPTION WHEN OTHERS THEN NULL;
  END;
  BEGIN
    RETURN to_timestamp(s, 'MM/DD/YYYY');
  EXCEPTION WHEN OTHERS THEN NULL;
  END;
  BEGIN
    RETURN to_timestamp(s, 'DD/MM/YYYY HH24:MI:SS');
  EXCEPTION WHEN OTHERS THEN NULL;
  END;
  BEGIN
    RETURN to_timestamp(s, 'DD/MM/YYYY');
  EXCEPTION WHEN OTHERS THEN NULL;
  END;
  BEGIN
    RETURN to_timestamp(s, 'YYYY-MM-DD');
  EXCEPTION WHEN OTHERS THEN NULL;
  END;
  BEGIN
    RETURN to_timestamp(s, 'MM-DD-YYYY');
  EXCEPTION WHEN OTHERS THEN NULL;
  END;
  RETURN NULL;
END;
$$ LANGUAGE plpgsql IMMUTABLE;

-- Helper: parse currency text (e.g. '$78.26 ', '$1,234.56') to double; returns NULL on failure
CREATE OR REPLACE FUNCTION _aprima_parse_currency(t text)
RETURNS double precision AS $$
DECLARE
  s text;
BEGIN
  s := trim(t);
  IF s = '' OR s IS NULL THEN RETURN NULL; END IF;
  s := regexp_replace(s, '[$,\s]', '', 'g');
  BEGIN
    RETURN s::double precision;
  EXCEPTION WHEN OTHERS THEN
    RETURN NULL;
  END;
END;
$$ LANGUAGE plpgsql IMMUTABLE;

-- =============================================================================
-- 1. aprima_charge_analysis (REQUIRED for KPIs, Denial, AR Ageing, Financial, etc.)
-- Built from aprima_visit_procedure + aprima_visit + aprima_list_procedure.
-- procedure_charge: from aprima_list_procedure.cost or purchasedservicecharge (when joined).
-- insurance_payment, patient_payment, adjustments, balances: no source in DB yet → 0.
-- =============================================================================
DROP VIEW IF EXISTS aprima_charge_analysis;
CREATE OR REPLACE VIEW aprima_charge_analysis AS
SELECT
    (hashtext(vp.visituid || '|' || vp.visitprocedureuid))::bigint AS superbill_id,
    COALESCE(vp.code, '')::text AS procedure_code,
    COALESCE(vp.displayorder, 0)::bigint AS display_order,
    v.provideruid::text AS provider,
    NULL::text AS payer_name,
    NULL::text AS plan_name,
    v.patientuid::text AS patient_id,
    NULL::text AS patient_name,
    NULL::double precision AS patient_program,
    COALESCE(
      _aprima_safe_timestamp(v.visitdate),
      _aprima_safe_timestamp(v.lastmodifieddate),
      _aprima_safe_timestamp(vp.lastmodifieddate)
    ) AS service_date_start,
    NULL::text AS superbill_status_name,
    v.servicesiteuid::text AS service_site,
    NULL::text AS modifier,
    NULL::text AS diagnosis_code,
    NULL::text AS diagnosis_pointer,
    NULL::text AS procedure_group,
    NULL::text AS account_type,
    -- Procedure charge from aprima_list_procedure (cost or purchasedservicecharge; strip $ and parse)
    COALESCE(
      (_aprima_parse_currency(lp.cost) * COALESCE(NULLIF(vp.unit, 0), 1))::bigint,
      (_aprima_parse_currency(lp.purchasedservicecharge) * COALESCE(NULLIF(vp.unit, 0), 1))::bigint,
      0
    )::bigint AS procedure_charge,
    _aprima_safe_timestamp(vp.lastmodifieddate) AS posting_date,
    0::double precision AS insurance_payment,
    0::double precision AS patient_payment,
    0::double precision AS insurance_adjustment,
    0::double precision AS patient_adjustment,
    0::double precision AS insurance_balance,
    0::double precision AS patient_balance,
    0::double precision AS total_balance,
    NULL::bigint AS is_batch_closed
FROM aprima_visit_procedure vp
JOIN aprima_visit v ON v.visituid = vp.visituid
LEFT JOIN aprima_list_procedure lp ON lp.procedureuid = vp.procedureuid
WHERE vp.isdelete IS DISTINCT FROM 1;

COMMENT ON VIEW aprima_charge_analysis IS 'From aprima_visit_procedure + aprima_visit + aprima_list_procedure. procedure_charge from lp.cost/purchasedservicecharge; payments/balances 0 until billing data available.';


-- =============================================================================
-- 2. aprima_report_lists (Financial Summarization report metadata)
-- Same schema as legacy accuron_report_lists. Fallback to empty view if table missing.
-- =============================================================================
DROP VIEW IF EXISTS aprima_report_lists;
DO $$
BEGIN
  EXECUTE 'CREATE VIEW aprima_report_lists AS SELECT category, report_name, subcategory, tablename, status, notes FROM accuron_report_lists';
EXCEPTION WHEN undefined_table THEN
  EXECUTE 'CREATE VIEW aprima_report_lists AS SELECT NULL::text AS category, NULL::text AS report_name, NULL::double precision AS subcategory, NULL::text AS tablename, NULL::text AS status, NULL::text AS notes WHERE 1 = 0';
END;
$$;
COMMENT ON VIEW aprima_report_lists IS 'Report metadata from accuron_report_lists when present; else empty. Same column names for API.';


-- =============================================================================
-- Optional: If your aprima_visit has different column names, create a view
-- that aliases to what the API expects. Only if you want to keep the API
-- column names without changing code. (Your current aprima_visit already
-- exists as a table; to use a view you would rename the table and create
-- this view with the original name.)
-- =============================================================================
-- =============================================================================
-- Diagnostic: after creating the view, run this to confirm rows and date range
-- (paste in psql or run as separate query):
--   SELECT COUNT(*) AS row_count,
--          MIN(service_date_start) AS min_date,
--          MAX(service_date_start) AS max_date
--   FROM aprima_charge_analysis;
-- If row_count > 0 but min_date/max_date are NULL, visitdate/lastmodifieddate
-- may be in a format not yet supported; add it to _aprima_safe_timestamp().
-- =============================================================================
