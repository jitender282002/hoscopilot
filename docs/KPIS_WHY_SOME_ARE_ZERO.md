# Why Some KPIs Show 0 (Total Payments, GCR, AR Balance, etc.)

## What you see

- **Total Charges** = 1854 ✓  
- **Total Visits** = 65410 ✓  
- **Total Payments** = 0  
- **Total Adjustments** = 0  
- **Total AR Balance** = 0  
- **GCR** = 0%  
- **90+ AR %** = 0%  
- **Insurance Days in AR** = 0  
- **Denial Rate** = 0%  

## Why

The dashboard gets financial data from the **aprima_charge_analysis** view. That view is built only from these Aprima tables:

- **aprima_visit_procedure** (procedures per visit)  
- **aprima_visit** (visit header)  
- **aprima_list_procedure** (procedure codes and **prices**)  

Those tables give us **charges** (procedure price × quantity), so **Total Charges** and **Total Visits** are correct.

They **do not** contain:

- Insurance or patient **payments**
- **Adjustments**
- **Balances** (AR)

So in the view we set those columns to **0**. As a result:

- **Total Payments** = sum of 0 → **0**
- **Total AR Balance** = sum of 0 → **0**
- **GCR** = payments ÷ charges → **0**
- **90+ AR %**, **Insurance Days in AR**, **Denial Rate** all depend on payments/balances/adjustments → **0**

So the zeros are expected with the **current** data source (Aprima visit + procedure + list_procedure only).

## How to get real numbers for those KPIs

You need a data source that has **payment**, **adjustment**, and **balance** by line or by visit. Two options:

### Option A: Use your legacy billing table (if you have it)

If you have a table like **charge_analysis_accuron** (or similar) that already has `insurance_payment`, `patient_payment`, `insurance_adjustment`, `patient_adjustment`, `insurance_balance`, `patient_balance`, `total_balance`, you can point the view at that table so the same dashboard shows real values:

```bash
psql "$DATABASE_URL" -f docs/scripts/create_aprima_views_from_legacy.sql
```

That script redefines **aprima_charge_analysis** to read from the legacy table. After that, Total Payments, GCR, AR Balance, 90+ AR %, and Denial Rate will use real data.

To switch back to Aprima-only (charges only, payments/balances = 0):

```bash
docker compose exec app python /app/scripts/run_aprima_views_from_env.py
```
(or run `docs/scripts/create_aprima_views.sql`).

### Option B: Add payment/balance data from another system

If payments and balances live in another system (billing, PM, or a different export), that data needs to be:

1. Loaded into a table (or view) that has the same column names as **aprima_charge_analysis** (or that we can map), and  
2. Combined with the charge data (e.g. by visit/procedure id) so the view can expose both charges and payments/balances.

Until that exists, the view will keep payment/balance columns at 0 and those KPIs will stay 0.

## Summary

| KPI                | Source in current view              | Why 0 or not |
|--------------------|-------------------------------------|--------------|
| Total Charges      | aprima_list_procedure (cost × unit) | Has data → **1854** |
| Total Visits       | aprima_visit (count)                | Has data → **65410** |
| Total Payments     | Set to 0 in view                    | No payment column in Aprima tables used → **0** |
| Total Adjustments  | Set to 0 in view                    | No adjustment column → **0** |
| Total AR Balance   | Set to 0 in view                    | No balance column → **0** |
| GCR, 90+ AR %, etc.| Depend on payments/balances         | 0 because those are 0 → **0** |

So: **the API is correct; the zeros are because the current Aprima source does not include payment, adjustment, or balance data.** To get non-zero values, use Option A (legacy table) or Option B (new billing feed).
