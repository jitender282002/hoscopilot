# Where Your Dashboard Numbers Come From

**For:** Client / non-technical readers  
**Purpose:** Explains in plain language which parts of your system (EHR/Aprima data) are used for each section of the Acuron analytics dashboard.

**Last updated:** February 2026

---

## In a nutshell

The Acuron dashboard gets its numbers from your **Aprima** data. Different screens use different types of that data:

- **Charges, payments, adjustments, and balances** → built from visit and procedure data (visits, procedures performed, and procedure pricing).
- **Visit counts** → from visit records (e.g. Total Visits).
- **Provider names** (e.g. “Dr. Smith”) → from your provider list when we show charts “by provider.”
- **Appointments** (if you use the appointment list) → from appointment records plus status and type (e.g. “Scheduled,” “Consultation”).

Nothing on the dashboard is made up — every number ties back to data in your system.

---

## Dashboard section by section

### Key Performance Indicators (KPIs)

**What you see:** Total Charges, Total Payments, Total Adjustments, Total AR Balance, Total Visits, GCR%, 90+ AR%, Insurance Days in AR, Denial Rate (and patient recall if shown).

**Where it comes from:**

- **Total Charges** — Sum of billed amounts (procedure charges) for the dates you selected.
- **Total Payments** — Insurance and patient payments in that period.
- **Total Adjustments** — Insurance and patient adjustments in that period.
- **Total AR Balance** — Outstanding balance (what’s still owed).
- **Total Visits** — Number of visits in the date range (from visit records).
- **GCR%** — Total payments ÷ total charges (how much of what you charged was collected).
- **90+ AR%** — Share of receivables that are older than 90 days.
- **Insurance Days in AR** — How old your insurance receivables are, on average.
- **Denial Rate** — Adjustments as a share of charges (used as a proxy for denials).
- **Patient recall** (if shown) — From patient/recall records (e.g. counts by provider).

All financial KPIs use the same underlying **charge-level data** (each line tied to a visit and procedure). Visit count uses **visit records** only.

---

### Unbilled Claim Summary

**What you see:** Charts such as “Provider vs Charts Open,” “Provider vs Ready to Bill,” and “Provider vs Average Lag” (and waiting list by provider if used).

**Where it comes from:**

- **Charts Open** — Count of claims that are not yet marked complete (still “open”).
- **Ready to Bill** — Count of claims in statuses like “office review,” “pending,” or “review.”
- **Average Lag** — Average number of days between the date of service and when the claim was posted.
- **Waiting list by provider** — Count of items on the waiting list per provider; provider names come from your provider list when available.

The numbers are based on the same **charge/claim data** as the KPIs, grouped by month and by provider.

---

### Denial Analytics

**What you see:** Denial trend over time, denial reasons, and denial insights. Some installations also show HL7/message data.

**Where it comes from:**

- **Trend and reasons** — Built from **adjustments** (insurance and patient) in your charge data, over time and by category where available.
- **Insights** — Short summaries derived from that same adjustment and charge data.
- **HL7 / message data** (if shown) — From your HL7 message and partner records (e.g. lab/partner message counts).

So denial analytics is driven by your **adjustments and, where applicable, message data**.

---

### Financial Summarization

**What you see:** Charges, payments, and adjustments over time; payments and charges by payer; collection rate by payer; charges and payments by service site; report list (if used); and payer/financial insights.

**Where it comes from:**

- **Charges / payments / adjustments over time** — Same **charge-level data** as KPIs, summed by month.
- **By payer** — Same data grouped by payer name (when payer is stored).
- **By service site** — Same data grouped by location (service site); **location names** (e.g. “Main Office”) come from your list of service sites when available.
- **Report list** — List of report names/categories for the Financial section; from your report list if that exists.
- **Insights** — Short summaries from charges, payments, and AR.

So Financial Summarization uses the same **charge and payment data** plus **service site names** and, optionally, your **report list**.

---

### Provider Performance

**What you see:** Number of visits per provider, revenue per visit per provider, and GCR% per provider (often with provider names like “Dr. Smith”).

**Where it comes from:**

- **Visits, revenue, GCR%** — Same **charge/visit data** as KPIs, broken down by provider.
- **Provider names** — From your **provider list** so the chart shows names instead of internal IDs.

So Provider Performance = **charge and visit data by provider** + **provider names** from your system.

---

### AR Ageing

**What you see:** Insurance ageing, patient ageing, and average days in AR (often by month).

**Where it comes from:**

- All of it comes from the same **charge and balance data** (insurance vs patient amounts, service dates, and outstanding balances) used elsewhere on the dashboard, just grouped and summarized to show how old the receivables are.

---

### Custom Reports

**What you see:** Reports you build by choosing which fields to include (e.g. provider, patient, service site, dates, amounts).

**Where it comes from:**

- The main numbers and dates come from the same **charge-level data** that powers the KPIs and Financial Summarization.
- If you pick “provider,” we can add **provider names** from your provider list.
- If you pick “patient,” we can add **patient names** from your person/patient list.
- If you pick “service site,” we can add **location names** from your service site list.

So Custom Reports = **charge data** plus optional **names** (provider, patient, location) from your lists.

---

### Appointments (if you use this feature)

**What you see:** A list of appointments with date/time, status (e.g. “Scheduled,” “Exam Room 2”), and type (e.g. “Consultation”).

**Where it comes from:**

- **Appointment list** — From your **appointment** records (date, time, provider, patient, location).
- **Status and type labels** — From your **appointment status** and **appointment type** lists (e.g. “Scheduled,” “EMG Consultation”) so you see meaningful names instead of codes.

So the appointment list = **appointment data** + **status and type names** from your reference lists.

---

## One-page summary (for quick reference)

| What you see on the dashboard | Where the information comes from (in plain terms) |
|-------------------------------|----------------------------------------------------|
| **KPIs** (charges, payments, AR, visits, GCR%, etc.) | Visit and procedure billing data; visit counts from visit records; patient recall from recall data |
| **Unbilled Claim Summary** | Same billing/claim data, filtered by status (open, ready to bill) and used for lag (days from service to post) |
| **Denial Analytics** | Adjustments from billing data; optionally HL7/message data |
| **Financial Summarization** | Same billing data by month, by payer, and by location; location names from your site list; report list from your report list |
| **Provider Performance** | Same billing data by provider; provider names from your provider list |
| **AR Ageing** | Same billing/balance data, summarized by age of receivable (insurance vs patient) |
| **Custom Reports** | Same billing data for the columns you choose; optional provider, patient, and location names from your lists |
| **Appointment list** | Appointment records plus status and type from your lists |

---

## Important points for your team

1. **One main data source for money metrics**  
   Most financial numbers (charges, payments, adjustments, AR, GCR, denials, provider performance, AR ageing) come from the same underlying **visit and procedure billing data**. We combine visit, procedure, and pricing information into one place so the dashboard can use it consistently.

2. **Visit count is separate**  
   “Total Visits” comes from **visit records** (count of visits in the date range), not from the billing rows.

3. **Names come from your reference lists**  
   Whenever the dashboard shows **provider names**, **patient names**, **location names**, or **appointment status/type names**, those labels come from your provider, person, service site, and appointment status/type lists — not from free text.

4. **Nothing is fabricated**  
   Every number and label on the dashboard can be traced back to data in your system (Aprima). There are no placeholder or fake figures.

---

*If your IT or integration team needs a technical mapping (e.g. which database tables/views back each metric), they can use the separate document: **ANALYTICS_TABLES_REFERENCE_FOR_CLIENT.md**.*
