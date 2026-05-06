-- =============================================================================
-- LEGACY: Use old table charge_analysis_accuron as aprima_charge_analysis
-- Only run if you need payment/balance/adjustment data from the old table.
-- Preferred: use aprima_* only (run create_aprima_views.sql / run_aprima_views_from_env.py).
-- Run: psql "$DATABASE_URL" -f docs/scripts/create_aprima_views_from_legacy.sql
-- =============================================================================
-- Schema matches charge_analysis_accuron column-for-column. See
-- docs/APRIMA_LEGACY_SCHEMA_COMPARISON.md for old table vs aprima_* mapping.
-- =============================================================================

DROP VIEW IF EXISTS aprima_charge_analysis;
CREATE VIEW aprima_charge_analysis AS
SELECT
    superbill_id,
    procedure_code,
    display_order,
    provider,
    payer_name,
    plan_name,
    patient_id,
    patient_name,
    patient_program,
    service_date_start,
    superbill_status_name,
    service_site,
    modifier,
    diagnosis_code,
    diagnosis_pointer,
    procedure_group,
    account_type,
    procedure_charge,
    posting_date,
    insurance_payment,
    patient_payment,
    insurance_adjustment,
    patient_adjustment,
    insurance_balance,
    patient_balance,
    total_balance,
    is_batch_closed
FROM charge_analysis_accuron;

COMMENT ON VIEW aprima_charge_analysis IS 'Legacy source: charge_analysis_accuron. Use when you need payment/balance/adjustment data.';
