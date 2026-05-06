#!/usr/bin/env python3
"""
Check whether UNUSED aprima tables have data that can be used for analytics.

Run from project root: python scripts/check_unused_aprima_tables.py [--output FILE]
Or in Docker: docker compose exec app python /app/scripts/check_unused_aprima_tables.py

For each aprima_* table that the app does NOT yet use, this script:
  - Counts rows (if 0, table is "empty - not useful until populated").
  - Lists columns and detects likely UID + name/label columns.
  - Shows 1–2 sample rows so you can see if data is meaningful.
  - Suggests "Usable for analytics: YES/MAYBE/NO" and how to link (e.g. join on provideruid).

Uses DATABASE_URL from environment (or .env). See docs/APRIMA_UNUSED_TABLES_GUIDE.md.
"""

import os
import sys
from io import StringIO

# Keep in sync with scripts/scan_aprima_tables.py
APRIMA_USED_BY_APP = {
    "aprima_charge_analysis",
    "aprima_report_lists",
    "aprima_visit",
    "aprima_visit_procedure",
    "aprima_list_procedure",
    "aprima_appointment",
    "aprima_list_service_site",
    "aprima_waiting_list_details",
    "aprima_patient",
    "aprima_hl7_message",
    "aprima_hl7_partner",
    "aprima_provider",
    "aprima_person",
    "aprima_list_appointment_status",
    "aprima_list_appointment_type",
    "aprima_visit_diagnosis",
}

# UID columns we use in analytics; tables that have these + a name/label can be used for resolution.
# Format: (uid_column_regex_or_name, name_column_candidates, analytics_use)
LINKABILITY_RULES = [
    (["provideruid"], ["name", "fullname", "displayname", "title"], "Provider name resolution"),
    (["personuid", "patientuid"], ["name", "fullname", "firstname", "lastname"], "Patient/person name resolution"),
    (["servicesiteuid"], ["name", "description"], "Service site name (already have aprima_list_service_site)"),
    (["appointmentstatusuid"], ["name", "description", "status"], "Appointment status name"),
    (["appointmenttypeuid"], ["name", "description", "type"], "Appointment type name"),
    (["procedureuid"], ["name", "description", "code"], "Procedure name (we use list_procedure for charge)"),
    (["financialcenteruid"], ["name", "description"], "Financial center name"),
    (["payeruid", "insuranceuid", "payerid"], ["name", "payername", "description"], "Payer/insurance name"),
    (["diagnosisuid", "diagnosiscode", "code"], ["name", "description", "diagnosisname"], "Diagnosis name"),
    (["useruid", "userid", "enteredbyuid"], ["name", "username", "fullname"], "User/staff name"),
]


def load_env():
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


def _columns_match(column_names_lower, uid_candidates, name_candidates):
    """Check if table has at least one UID-like and one name-like column."""
    uid_found = [c for c in uid_candidates if c.lower() in column_names_lower]
    name_found = [c for c in name_candidates if c.lower() in column_names_lower]
    return uid_found, name_found


def run_check(output_path=None):
    load_env()
    db_url = get_db_url()
    try:
        import psycopg
    except ImportError:
        print("Install psycopg: pip install 'psycopg[binary]'", file=sys.stderr)
        sys.exit(1)

    conn = psycopg.connect(db_url)
    cur = conn.cursor()

    cur.execute("""
        SELECT table_name
        FROM information_schema.tables
        WHERE table_schema = 'public' AND table_name LIKE 'aprima_%'
        ORDER BY table_name
    """)
    all_tables = [r[0] for r in cur.fetchall()]
    unused = [t for t in all_tables if t not in APRIMA_USED_BY_APP]

    out = StringIO()
    out.write("=" * 72 + "\n")
    out.write("Check: Can unused aprima tables be used for analytics?\n")
    out.write("=" * 72 + "\n")
    out.write(f"Unused tables: {len(unused)}\n")
    out.write("For each: row count, columns, linkability, sample rows, verdict.\n\n")

    if not unused:
        out.write("No unused aprima tables in DB. All aprima_* objects are already used.\n")
        cur.close()
        conn.close()
        result = out.getvalue()
        print(result)
        if output_path:
            with open(output_path, "w") as f:
                f.write(result)
        return 0

    for table in sorted(unused):
        out.write("\n" + "-" * 72 + "\n")
        out.write(f"Table: {table}\n")
        out.write("-" * 72 + "\n")

        # Row count
        try:
            cur.execute(f'SELECT COUNT(*) FROM "{table}"')
            count = cur.fetchone()[0]
        except Exception as e:
            out.write(f"  Row count: ERROR - {e}\n")
            out.write("  Verdict: NO (cannot query table)\n")
            continue
        out.write(f"  Row count: {count}\n")

        if count == 0:
            out.write("  Verdict: NO - Table is empty. Not useful for analytics until populated.\n")
            continue

        # Columns
        cur.execute("""
            SELECT column_name
            FROM information_schema.columns
            WHERE table_schema = 'public' AND table_name = %s
            ORDER BY ordinal_position
        """, (table,))
        columns = [r[0] for r in cur.fetchall()]
        cols_lower = {c.lower() for c in columns}
        out.write(f"  Columns ({len(columns)}): {', '.join(columns[:12])}")
        if len(columns) > 12:
            out.write(f" ... +{len(columns) - 12} more")
        out.write("\n")

        # Linkability: does this table have UID + name we can use?
        link_uses = []
        for uid_cands, name_cands, use in LINKABILITY_RULES:
            uid_found, name_found = _columns_match(cols_lower, uid_cands, name_cands)
            if uid_found and name_found:
                link_uses.append(f"{use} (e.g. join on {uid_found[0]} -> {name_found[0]})")

        any_uid = [c for c in columns if "uid" in c.lower() or c.lower() in ("id", "code")]
        any_name = [c for c in columns if "name" in c.lower() or "description" in c.lower() or "title" in c.lower()]

        if link_uses:
            out.write("  Linkability: YES - Can be used for:\n")
            for u in link_uses:
                out.write(f"    - {u}\n")
        else:
            if any_uid and any_name:
                out.write(f"  Linkability: MAYBE - Has UID-like ({', '.join(any_uid[:3])}) and name-like ({', '.join(any_name[:3])}). Consider joining for labels.\n")
            else:
                out.write("  Linkability: UNKNOWN - No obvious UID+name pair. Check columns and docs/APRIMA_UNUSED_TABLES_GUIDE.md.\n")

        # Sample rows (up to 2, first few columns to avoid huge output)
        sample_cols = columns[:8]
        try:
            cols_quoted = ", ".join(f'"{c}"' for c in sample_cols)
            cur.execute(f'SELECT {cols_quoted} FROM "{table}" LIMIT 2')
            sample_rows = cur.fetchall()
        except Exception as e:
            sample_rows = []
            out.write(f"  Sample: Could not fetch - {e}\n")
        if sample_rows:
            out.write("  Sample row(s):\n")
            for i, row in enumerate(sample_rows):
                parts = [f"    {sample_cols[j]}={repr(row[j])[:40]}" for j in range(len(sample_cols))]
                out.write(" ".join(parts) + "\n")

        # Verdict
        if link_uses:
            out.write("  Verdict: YES - Data present and linkable. Wire via model + resolution or join; see docs/APRIMA_UNUSED_TABLES_GUIDE.md.\n")
        elif count > 0 and any_uid and any_name:
            out.write("  Verdict: MAYBE - Has data and UID/name-like columns. Inspect schema and wire if it matches an analytics need.\n")
        elif count > 0:
            out.write("  Verdict: MAYBE - Has data. Check docs/APRIMA_UNUSED_TABLES_GUIDE.md for suggested use by table name.\n")
        else:
            out.write("  Verdict: NO - Empty or not linkable.\n")

    cur.close()
    conn.close()
    out.write("\n" + "=" * 72 + "\n")
    out.write("Summary: Use 'YES' tables first; add model + resolution and add to APRIMA_USED_BY_APP in scan_aprima_tables.py.\n")
    out.write("=" * 72 + "\n")
    result = out.getvalue()
    print(result)
    if output_path:
        with open(output_path, "w") as f:
            f.write(result)
        print(f"Written to {output_path}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Check if unused aprima tables can be used for analytics")
    parser.add_argument("--output", "-o", metavar="FILE", help="Write report to FILE")
    args = parser.parse_args()
    sys.exit(run_check(output_path=args.output))
