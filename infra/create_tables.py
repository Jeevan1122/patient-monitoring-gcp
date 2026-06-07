"""
Creates all BigQuery tables for
Patient Monitoring Platform
"""
from google.cloud import bigquery
import os

PROJECT_ID = os.getenv("GCP_PROJECT_ID", "ecommerce-dashboard-497321")
DATASET    = "patient_monitoring"
client     = bigquery.Client(project=PROJECT_ID)

TABLES = {
    "raw_vitals": [
        bigquery.SchemaField("patient_id",   "STRING",    mode="REQUIRED"),
        bigquery.SchemaField("ward",         "STRING",    mode="REQUIRED"),
        bigquery.SchemaField("heart_rate",   "INTEGER",   mode="REQUIRED"),
        bigquery.SchemaField("systolic_bp",  "INTEGER",   mode="REQUIRED"),
        bigquery.SchemaField("diastolic_bp", "INTEGER",   mode="REQUIRED"),
        bigquery.SchemaField("spo2",         "FLOAT",     mode="REQUIRED"),
        bigquery.SchemaField("temperature_c","FLOAT",     mode="REQUIRED"),
        bigquery.SchemaField("severity",     "STRING",    mode="REQUIRED"),
        bigquery.SchemaField("alerts",       "STRING",    mode="REQUIRED"),
        bigquery.SchemaField("is_critical",  "BOOLEAN",   mode="REQUIRED"),
        bigquery.SchemaField("recorded_at",  "TIMESTAMP", mode="REQUIRED"),
        bigquery.SchemaField("processed_at", "TIMESTAMP", mode="REQUIRED"),
    ],
    "lab_results": [
        bigquery.SchemaField("patient_id",  "STRING",    mode="REQUIRED"),
        bigquery.SchemaField("test_type",   "STRING",    mode="REQUIRED"),
        bigquery.SchemaField("value",       "FLOAT",     mode="REQUIRED"),
        bigquery.SchemaField("unit",        "STRING",    mode="REQUIRED"),
        bigquery.SchemaField("flagged",     "BOOLEAN",   mode="REQUIRED"),
        bigquery.SchemaField("recorded_at", "TIMESTAMP", mode="REQUIRED"),
        bigquery.SchemaField("processed_at","TIMESTAMP", mode="REQUIRED"),
    ],
    "ward_aggregates": [
        bigquery.SchemaField("ward",            "STRING",    mode="REQUIRED"),
        bigquery.SchemaField("avg_heart_rate",  "FLOAT",     mode="REQUIRED"),
        bigquery.SchemaField("avg_spo2",        "FLOAT",     mode="REQUIRED"),
        bigquery.SchemaField("avg_temperature", "FLOAT",     mode="REQUIRED"),
        bigquery.SchemaField("critical_count",  "INTEGER",   mode="REQUIRED"),
        bigquery.SchemaField("total_readings",  "INTEGER",   mode="REQUIRED"),
        bigquery.SchemaField("window_start",    "TIMESTAMP", mode="REQUIRED"),
        bigquery.SchemaField("window_end",      "TIMESTAMP", mode="REQUIRED"),
    ],
    "patient_risk_scores": [
        bigquery.SchemaField("patient_id",     "STRING",  mode="REQUIRED"),
        bigquery.SchemaField("risk_score",     "FLOAT",   mode="REQUIRED"),
        bigquery.SchemaField("risk_tier",      "STRING",  mode="REQUIRED"),
        bigquery.SchemaField("critical_count", "INTEGER", mode="REQUIRED"),
        bigquery.SchemaField("max_heart_rate", "INTEGER", mode="REQUIRED"),
        bigquery.SchemaField("min_spo2",       "FLOAT",   mode="REQUIRED"),
        bigquery.SchemaField("max_temp",       "FLOAT",   mode="REQUIRED"),
        bigquery.SchemaField("total_readings", "INTEGER", mode="REQUIRED"),
        bigquery.SchemaField("score_date",     "DATE",    mode="REQUIRED"),
        bigquery.SchemaField("last_reading",   "TIMESTAMP",mode="REQUIRED"),
    ],
    "clinical_alerts": [
        bigquery.SchemaField("alert_id",    "STRING",    mode="REQUIRED"),
        bigquery.SchemaField("patient_id",  "STRING",    mode="REQUIRED"),
        bigquery.SchemaField("ward",        "STRING",    mode="REQUIRED"),
        bigquery.SchemaField("alert_type",  "STRING",    mode="REQUIRED"),
        bigquery.SchemaField("severity",    "STRING",    mode="REQUIRED"),
        bigquery.SchemaField("metric",      "STRING",    mode="REQUIRED"),
        bigquery.SchemaField("value",       "FLOAT",     mode="REQUIRED"),
        bigquery.SchemaField("threshold",   "STRING",    mode="REQUIRED"),
        bigquery.SchemaField("message",     "STRING",    mode="REQUIRED"),
        bigquery.SchemaField("detected_at", "TIMESTAMP", mode="REQUIRED"),
    ],
    "gemini_reports": [
        bigquery.SchemaField("report_id",     "STRING",    mode="REQUIRED"),
        bigquery.SchemaField("report_date",   "DATE",      mode="REQUIRED"),
        bigquery.SchemaField("report_text",   "STRING",    mode="REQUIRED"),
        bigquery.SchemaField("wards_analyzed","INTEGER",   mode="REQUIRED"),
        bigquery.SchemaField("critical_events","INTEGER",  mode="REQUIRED"),
        bigquery.SchemaField("generated_at",  "TIMESTAMP", mode="REQUIRED"),
    ],
}

print("Creating BigQuery tables...")
print()
for table_name, schema in TABLES.items():
    table_id = f"{PROJECT_ID}.{DATASET}.{table_name}"
    table    = bigquery.Table(table_id, schema=schema)
    try:
        client.create_table(table)
        print(f"  ✅ Created : {table_name}")
    except Exception as e:
        if "Already Exists" in str(e):
            print(f"  ✅ Exists  : {table_name}")
        else:
            print(f"  ❌ Error   : {table_name} — {e}")
print()
print("✅ All tables ready!")
