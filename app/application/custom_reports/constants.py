"""Constants for custom reports."""

# Available columns from aprima_charge_analysis table for custom reports
# These are the columns users can select for output filters, X-axis, and Y-axis

CHARGE_ANALYSIS_COLUMNS = {
    # Identifier columns
    "superbill_id": {
        "display_name": "Superbill ID",
        "description": "Unique identifier for the superbill",
        "data_type": "integer",
        "category": "identifier",
    },
    "procedure_code": {
        "display_name": "Procedure Code",
        "description": "CPT/procedure code",
        "data_type": "string",
        "category": "identifier",
    },
    "patient_id": {
        "display_name": "Patient ID",
        "description": "Unique patient identifier",
        "data_type": "string",
        "category": "identifier",
    },
    
    # Provider & Payer columns
    "provider": {
        "display_name": "Provider",
        "description": "Rendering provider name",
        "data_type": "string",
        "category": "provider",
    },
    "payer_name": {
        "display_name": "Payer Name",
        "description": "Insurance payer name",
        "data_type": "string",
        "category": "payer",
    },
    "plan_name": {
        "display_name": "Plan Name",
        "description": "Insurance plan name",
        "data_type": "string",
        "category": "payer",
    },
    
    # Patient columns
    "patient_name": {
        "display_name": "Patient Name",
        "description": "Patient full name",
        "data_type": "string",
        "category": "patient",
    },
    
    # Date columns
    "service_date_start": {
        "display_name": "Service Date",
        "description": "Date of service",
        "data_type": "date",
        "category": "date",
    },
    "posting_date": {
        "display_name": "Posting Date",
        "description": "Date when charges were posted",
        "data_type": "date",
        "category": "date",
    },
    
    # Status & Location columns
    "superbill_status_name": {
        "display_name": "Superbill Status",
        "description": "Current status of the superbill",
        "data_type": "string",
        "category": "status",
    },
    "service_site": {
        "display_name": "Service Site",
        "description": "Location where service was provided",
        "data_type": "string",
        "category": "location",
    },
    
    # Clinical columns
    "modifier": {
        "display_name": "Modifier",
        "description": "Procedure modifier codes",
        "data_type": "string",
        "category": "clinical",
    },
    "diagnosis_code": {
        "display_name": "Diagnosis Code",
        "description": "ICD diagnosis code",
        "data_type": "string",
        "category": "clinical",
    },
    "procedure_group": {
        "display_name": "Procedure Group",
        "description": "Grouping category for procedures",
        "data_type": "string",
        "category": "clinical",
    },
    "account_type": {
        "display_name": "Account Type",
        "description": "Type of account",
        "data_type": "string",
        "category": "clinical",
    },
    
    # Financial columns - Charges
    "procedure_charge": {
        "display_name": "Procedure Charge",
        "description": "Charge amount for the procedure",
        "data_type": "numeric",
        "category": "financial",
    },
    
    # Financial columns - Payments
    "insurance_payment": {
        "display_name": "Insurance Payment",
        "description": "Payment received from insurance",
        "data_type": "numeric",
        "category": "financial",
    },
    "patient_payment": {
        "display_name": "Patient Payment",
        "description": "Payment received from patient",
        "data_type": "numeric",
        "category": "financial",
    },
    
    # Financial columns - Adjustments
    "insurance_adjustment": {
        "display_name": "Insurance Adjustment",
        "description": "Adjustment from insurance",
        "data_type": "numeric",
        "category": "financial",
    },
    "patient_adjustment": {
        "display_name": "Patient Adjustment",
        "description": "Adjustment from patient",
        "data_type": "numeric",
        "category": "financial",
    },
    
    # Financial columns - Balances (AR)
    "insurance_balance": {
        "display_name": "Insurance Balance",
        "description": "Outstanding balance from insurance",
        "data_type": "numeric",
        "category": "financial",
    },
    "patient_balance": {
        "display_name": "Patient Balance",
        "description": "Outstanding balance from patient",
        "data_type": "numeric",
        "category": "financial",
    },
    "total_balance": {
        "display_name": "Total Balance",
        "description": "Total outstanding balance (AR)",
        "data_type": "numeric",
        "category": "financial",
    },
}

# List of all available column names for validation
AVAILABLE_COLUMNS = list(CHARGE_ANALYSIS_COLUMNS.keys())

# Columns suitable for X-axis (typically categorical or date columns for grouping)
X_AXIS_COLUMNS = [
    "provider",
    "payer_name",
    "plan_name",
    "service_date_start",
    "posting_date",
    "superbill_status_name",
    "service_site",
    "procedure_code",
    "procedure_group",
    "account_type",
    "diagnosis_code",
]

# Columns suitable for Y-axis (typically numeric columns for aggregation)
Y_AXIS_COLUMNS = [
    "procedure_charge",
    "insurance_payment",
    "patient_payment",
    "insurance_adjustment",
    "patient_adjustment",
    "insurance_balance",
    "patient_balance",
    "total_balance",
]

# Column categories for UI grouping
COLUMN_CATEGORIES = {
    "identifier": "Identifiers",
    "provider": "Provider",
    "payer": "Payer/Insurance",
    "patient": "Patient",
    "date": "Dates",
    "status": "Status",
    "location": "Location",
    "clinical": "Clinical",
    "financial": "Financial",
}

# Table name constant
CHARGE_ANALYSIS_TABLE = "aprima_charge_analysis"
