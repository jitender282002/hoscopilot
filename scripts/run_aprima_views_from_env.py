#!/usr/bin/env python3
"""
Run docs/scripts/create_aprima_views.sql using DATABASE_URL from .env.
Usage: python scripts/run_aprima_views_from_env.py
"""
import os
import sys

# Load .env from project root
ROOT = os.path.join(os.path.dirname(__file__), "..")
ENV_PATH = os.path.join(ROOT, ".env")
SQL_PATH = os.path.join(ROOT, "docs", "scripts", "create_aprima_views.sql")

if os.path.isfile(ENV_PATH):
    with open(ENV_PATH) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                k, v = k.strip(), v.strip().strip('"').strip("'")
                if k and v and k not in os.environ:
                    os.environ[k] = v

url = os.environ.get("DATABASE_URL")
if not url:
    print("DATABASE_URL not set in .env", file=sys.stderr)
    sys.exit(1)
if url.startswith("postgresql+psycopg://"):
    url = url.replace("postgresql+psycopg://", "postgresql://", 1)

if not os.path.isfile(SQL_PATH):
    print(f"SQL file not found: {SQL_PATH}", file=sys.stderr)
    sys.exit(1)

try:
    import psycopg
except ImportError:
    print("Install psycopg: pip install 'psycopg[binary]'", file=sys.stderr)
    sys.exit(1)

sql = open(SQL_PATH).read()
# Run each statement (split by semicolon at end of line, but function body has semicolons)
# psycopg doesn't run multiple statements by default; use execute with the whole script
conn = psycopg.connect(url)
conn.autocommit = True
cur = conn.cursor()
try:
    cur.execute(sql)
    print("Views created successfully.")
except Exception as e:
    print(f"Error: {e}", file=sys.stderr)
    sys.exit(1)
finally:
    cur.close()
    conn.close()
