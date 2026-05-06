#!/usr/bin/env python3
"""
Verify that aprima_* tables in the database have the columns expected by the analytics API.
Run from project root with: python scripts/verify_aprima_columns.py
Uses DATABASE_URL from environment (or .env if loaded).
"""

import os
import sys

# Expected columns per table (as used in analytics code / ORM models)
EXPECTED_COLUMNS = {
    "aprima_charge_analysis": [
        "superbill_id", "procedure_code", "display_order", "provider", "payer_name",
        "plan_name", "patient_id", "patient_name", "patient_program", "service_date_start",
        "superbill_status_name", "service_site", "modifier", "diagnosis_code", "diagnosis_pointer",
        "procedure_group", "account_type", "procedure_charge", "posting_date",
        "insurance_payment", "patient_payment", "insurance_adjustment", "patient_adjustment",
        "insurance_balance", "patient_balance", "total_balance", "is_batch_closed",
    ],
    "aprima_visit": [
        "visituid", "visitdate", "patientuid", "provideruid", "renderingprovideruid",
        "servicesiteuid", "financialcenteruid", "clinicalnotetypeuid", "lastmodifieddate",
    ],
    "aprima_appointment": [
        "appointmentuid", "startdatetime", "enddatetime", "appointmentstatusuid", "provideruid",
        "patientuid", "servicesiteuid", "lastmodifieddate",
    ],
    "aprima_list_service_site": [
        "servicesiteuid", "externalid", "name", "address", "phone1", "phone2",
        "primarycontact", "financialcenteruid", "servicesitetypeuid",
    ],
    "aprima_waiting_list_details": [
        "waitinglistdetailuid", "provideruid", "startdatetime", "patientuid", "appointmentuid",
    ],
    "aprima_report_lists": [
        "category", "report_name", "subcategory", "tablename", "status", "notes",
    ],
    "aprima_patient": [
        "personuid", "provideruid", "lastmodifieddate",
    ],
    "aprima_hl7_message": [
        "hl7partnermessageuid", "status", "hl7messageuid",
    ],
    "aprima_hl7_partner": [
        # Only COUNT(*) used; we just need the table to exist (no specific columns)
    ],
    "aprima_provider": [
        "provideruid", "name", "fullname",
    ],
    "aprima_person": [
        "personuid", "name", "fullname", "firstname", "lastname",
    ],
    "aprima_list_appointment_status": [
        "appointmentstatusuid", "name", "description",
    ],
    "aprima_list_appointment_type": [
        "appointmenttypeuid", "name", "notes",
    ],
    "aprima_visit_diagnosis": [
        "visitdiagnosisuid", "visituid", "code", "code10", "name",
    ],
}


def load_env():
    """Load .env if present."""
    env_path = os.path.join(os.path.dirname(__file__), "..", ".env")
    if os.path.isfile(env_path):
        with open(env_path) as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    k, v = k.strip(), v.strip()
                    if k and v and k not in os.environ:
                        os.environ[k] = v.strip('"').strip("'")


def get_db_url():
    url = os.getenv("DATABASE_URL")
    if not url:
        print("DATABASE_URL not set. Set it in .env or environment.", file=sys.stderr)
        sys.exit(1)
    # psycopg connection string: postgresql+psycopg:// -> postgresql://
    if url.startswith("postgresql+psycopg://"):
        url = url.replace("postgresql+psycopg://", "postgresql://", 1)
    return url


def run_verification():
    load_env()
    db_url = get_db_url()

    try:
        import psycopg
    except ImportError:
        print("Install psycopg: pip install psycopg[binary]", file=sys.stderr)
        sys.exit(1)

    conn = psycopg.connect(db_url)
    cur = conn.cursor()

    print("=" * 60)
    print("Aprima table column check (expected by analytics API)")
    print("=" * 60)

    all_ok = True
    for table, expected in EXPECTED_COLUMNS.items():
        cur.execute(
            """
            SELECT column_name
            FROM information_schema.columns
            WHERE table_schema = 'public' AND table_name = %s
            ORDER BY ordinal_position
            """,
            (table,),
        )
        existing = {row[0].lower() for row in cur.fetchall()}

        if not existing:
            print(f"\n[MISSING TABLE] {table}")
            if expected:
                print(f"  Expected columns: {len(expected)}. Table not found in DB.")
            else:
                print(f"  Table not found (code only uses COUNT(*)).")
            all_ok = False
            continue

        missing = [c for c in expected if c.lower() not in existing]
        if missing:
            print(f"\n[MISMATCH] {table}")
            print(f"  Missing columns in DB: {missing}")
            all_ok = False
        elif expected:
            print(f"\n[OK] {table} – all {len(expected)} expected columns present")
        else:
            print(f"\n[OK] {table} – table exists (no specific columns required)")

    cur.close()
    conn.close()

    print("\n" + "=" * 60)
    if all_ok:
        print("All checked tables have the columns required by the analytics API.")
    else:
        print("Some tables are missing or have missing columns. Update DB/view or map columns in code.")
    print("=" * 60)
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(run_verification())
