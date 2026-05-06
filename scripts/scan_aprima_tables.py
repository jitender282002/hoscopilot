#!/usr/bin/env python3
"""
Scan the database for all tables/views whose names start with 'aprima_' and list their columns.
Run from project root: python scripts/scan_aprima_tables.py [--output FILE] [--usage]
Or in Docker: docker compose exec app python /app/scripts/scan_aprima_tables.py [--output /app/aprima_schema.txt]
Uses DATABASE_URL from environment (or .env if loaded).
Output: table name and each column with data type (and ordinal position).
Use --output FILE to write the report to a file.
Use --usage to print which aprima objects are USED by the app vs present in DB but NOT USED.
After scanning, see docs/APRIMA_TABLES_USAGE.md and docs/APRIMA_SCAN_ANALYSIS.md.
"""

import argparse
import os
import sys
from io import StringIO

# Aprima tables/views the app actually uses (queries or builds). Rest of aprima_* in DB are "available but unused".
APRIMA_USED_BY_APP = {
    "aprima_charge_analysis",   # view we create; KPIs, denial, AR, financial, custom reports, forecast, chatbot
    "aprima_report_lists",      # view we create; financial summarization metadata
    "aprima_visit",             # KPIs Total Visits, provider performance, charge_analysis view source
    "aprima_visit_procedure",   # charge_analysis view source
    "aprima_list_procedure",    # charge_analysis view source (procedure charge)
    "aprima_appointment",       # appointment report, forecast, chatbot
    "aprima_list_service_site", # service site API
    "aprima_waiting_list_details",  # unbilled / waiting list
    "aprima_patient",           # KPIs patient recall
    "aprima_hl7_message",       # denial analytics HL7
    "aprima_hl7_partner",       # denial analytics HL7
    "aprima_provider",         # provider UID -> name (provider performance, unbilled, custom reports)
    "aprima_person",            # patient/person UID -> name (custom reports: patient_name when patient_id selected)
    "aprima_list_appointment_status",   # appointment status name in GET /analytics/appointments
    "aprima_list_appointment_type",     # appointment type name in GET /analytics/appointments
    "aprima_visit_diagnosis",   # visit-level diagnosis (model + ready for diagnosis-by-visit or custom reports)
}
# aprima_list_service_site used for service site API and for resolving service_site in financial summarization
# ORM exists but may not be queried or table name may differ in DB:
# aprima_patient_medication_history, aprima_provider_list_clean

# Suggested use for unused tables (by exact name or by pattern). See docs/APRIMA_UNUSED_TABLES_GUIDE.md.
UNUSED_TABLE_SUGGESTIONS = {
    "aprima_list_appointment_status": "Appointment status name; use resolve_appointment_status_names() in appointment list APIs",
    "aprima_provider_directory": "Provider directory / NPI; use like aprima_provider for name or type",
    "aprima_list_payer": "Payer name for Financial Summarization 'by payer'",
    "aprima_payer": "Payer name for Financial Summarization 'by payer'",
    "aprima_insurance": "Insurance/plan name; link to visit or claim for by-payer analytics",
    "aprima_list_diagnosis": "Diagnosis name; resolve code in custom reports or denial analytics",
    "aprima_list_procedure": "Procedure name/description; add procedure_name in custom reports when procedure_code selected",
    "aprima_financial_center": "Financial center name; resolve financialcenteruid in visit or service_site",
    "aprima_list_financial_center": "Financial center name; resolve financialcenteruid",
    "aprima_list_medication": "Medication list; clinical/quality reports",
    "aprima_immunization_history": "Immunization history; clinical/quality reports",
    "aprima_visit_diagnosis": "Visit-level diagnosis; join to visit for custom reports or denial",
    "aprima_list_appointment_type": "Appointment type name; join when returning appointment lists",
    "aprima_coverage": "Coverage/plan; by-payer or by-plan analytics",
    "aprima_user": "User/staff name; resolve when analytics show 'by user' or 'entered by'",
    "aprima_list_user": "User/staff name; resolve for 'by user' analytics",
}


def _suggested_use(table_name: str) -> str:
    """Return a short suggested use for an unused table, or generic hint by pattern."""
    if table_name in UNUSED_TABLE_SUGGESTIONS:
        return UNUSED_TABLE_SUGGESTIONS[table_name]
    if "_history" in table_name:
        return "History/audit data; use for trends or timeline APIs"
    if table_name.startswith("aprima_list_"):
        return "List/lookup: resolve UID to name in reports or analytics"
    return "Add model + resolution or query; see docs/APRIMA_UNUSED_TABLES_GUIDE.md"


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
    if url.startswith("postgresql+psycopg://"):
        url = url.replace("postgresql+psycopg://", "postgresql://", 1)
    return url


def run_scan(output_path=None, usage_only=False):
    load_env()
    db_url = get_db_url()

    try:
        import psycopg
    except ImportError:
        print("Install psycopg: pip install 'psycopg[binary]'", file=sys.stderr)
        sys.exit(1)

    conn = psycopg.connect(db_url)
    cur = conn.cursor()

    # All tables/views in public schema whose name starts with aprima_
    cur.execute(
        """
        SELECT table_name, table_type
        FROM information_schema.tables
        WHERE table_schema = 'public'
          AND table_name LIKE 'aprima_%'
        ORDER BY table_name
        """
    )
    rows = cur.fetchall()
    tables = [r[0] for r in rows]
    table_types = {r[0]: r[1] for r in rows}  # BASE TABLE | VIEW

    used = [t for t in tables if t in APRIMA_USED_BY_APP]
    unused = [t for t in tables if t not in APRIMA_USED_BY_APP]

    if usage_only:
        cur.close()
        conn.close()
        out = StringIO()
        out.write("Aprima objects in DB: used by app vs not used\n")
        out.write("=" * 60 + "\n")
        out.write(f"Total in DB: {len(tables)}\n")
        out.write(f"Used by app: {len(used)}\n")
        out.write(f"In DB but not used: {len(unused)}\n\n")
        out.write("Used by app:\n")
        for t in sorted(used):
            out.write(f"  - {t}\n")
        out.write("\nIn DB but not used (suggested use – see docs/APRIMA_UNUSED_TABLES_GUIDE.md):\n")
        for t in sorted(unused):
            out.write(f"  - {t}\n    -> {_suggested_use(t)}\n")
        result = out.getvalue()
        print(result)
        if output_path:
            with open(output_path, "w") as f:
                f.write(result)
        return 0

    out = StringIO()
    if not tables:
        out.write("No tables found with name starting with 'aprima_' in schema 'public'.\n")
        cur.close()
        conn.close()
        result = out.getvalue()
        print(result)
        if output_path:
            with open(output_path, "w") as f:
                f.write(result)
        return 0

    out.write("=" * 70 + "\n")
    out.write("Aprima tables/views and columns (schema: public)\n")
    out.write("=" * 70 + "\n")

    for table in tables:
        cur.execute(
            """
            SELECT column_name, data_type, ordinal_position
            FROM information_schema.columns
            WHERE table_schema = 'public' AND table_name = %s
            ORDER BY ordinal_position
            """,
            (table,),
        )
        rows = cur.fetchall()
        ttype = table_types.get(table, "")
        out.write(f"\n{table}  ({ttype})\n")
        out.write("-" * 70 + "\n")
        for col_name, data_type, pos in rows:
            out.write(f"  {pos:3}  {col_name:<40}  {data_type}\n")

    # Usage summary: which are used by app vs not
    out.write("\n" + "=" * 70 + "\n")
    out.write(f"Total in DB: {len(tables)} (tables + views)\n")
    out.write(f"Used by app: {len(used)}  |  In DB but not used: {len(unused)}\n")
    out.write("=" * 70 + "\n")
    if unused:
        out.write("\nNot used by app (suggested use – see docs/APRIMA_UNUSED_TABLES_GUIDE.md):\n")
        for t in sorted(unused):
            out.write(f"  - {t}\n    -> {_suggested_use(t)}\n")
    out.write("\nUsed by app:\n")
    for t in sorted(used):
        out.write(f"  - {t}\n")

    cur.close()
    conn.close()
    result = out.getvalue()
    print(result)
    if output_path:
        with open(output_path, "w") as f:
            f.write(result)
        print(f"Written to {output_path}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Scan DB for aprima_* tables and columns")
    parser.add_argument("--output", "-o", metavar="FILE", help="Write report to FILE")
    parser.add_argument("--usage", "-u", action="store_true", help="Only print used vs unused summary (no column listing)")
    args = parser.parse_args()
    sys.exit(run_scan(output_path=args.output, usage_only=args.usage))
