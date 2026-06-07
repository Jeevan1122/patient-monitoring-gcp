"""
Gemini AI Clinical Report Generator
Analyzes patient monitoring data
and generates clinical insights
"""
import os
import uuid
import json
import requests
from datetime import datetime, timezone, date
from dotenv import load_dotenv
from google.cloud import bigquery

load_dotenv()

PROJECT_ID     = os.getenv("GCP_PROJECT_ID", "ecommerce-dashboard-497321")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
DATASET        = "patient_monitoring"
BQ             = bigquery.Client(project=PROJECT_ID)

def ask_gemini(prompt):
    url     = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={GEMINI_API_KEY}"
    payload = {"contents": [{"parts": [{"text": prompt}]}]}
    try:
        response = requests.post(url, json=payload, timeout=30)
        data     = response.json()
        return data["candidates"][0]["content"]["parts"][0]["text"]
    except Exception as e:
        return None

def get_ward_summary():
    rows = BQ.query(f"""
        SELECT
            ward,
            COUNT(*)                        AS readings,
            COUNTIF(severity = 'CRITICAL')  AS critical,
            ROUND(AVG(heart_rate), 1)       AS avg_hr,
            ROUND(MIN(spo2), 2)             AS min_spo2,
            ROUND(MAX(temperature_c), 2)    AS max_temp,
            COUNT(DISTINCT patient_id)      AS patients
        FROM `{PROJECT_ID}.{DATASET}.raw_vitals`
        WHERE DATE(recorded_at) = CURRENT_DATE()
        GROUP BY ward
        ORDER BY critical DESC
    """).result()
    return [dict(row) for row in rows]

def get_high_risk_patients():
    rows = BQ.query(f"""
        SELECT
            patient_id,
            ward,
            COUNTIF(severity = 'CRITICAL')  AS critical_count,
            ROUND(AVG(heart_rate), 1)        AS avg_hr,
            ROUND(MIN(spo2), 2)              AS min_spo2,
            MAX(temperature_c)               AS max_temp
        FROM `{PROJECT_ID}.{DATASET}.raw_vitals`
        WHERE DATE(recorded_at) = CURRENT_DATE()
        GROUP BY patient_id, ward
        HAVING critical_count >= 2
        ORDER BY critical_count DESC
        LIMIT 10
    """).result()
    return [dict(row) for row in rows]

def get_recent_alerts():
    rows = BQ.query(f"""
        SELECT alert_type, metric, severity,
               COUNT(*) AS count,
               MAX(detected_at) AS latest
        FROM `{PROJECT_ID}.{DATASET}.clinical_alerts`
        WHERE DATE(detected_at) = CURRENT_DATE()
        GROUP BY alert_type, metric, severity
        ORDER BY count DESC
        LIMIT 10
    """).result()
    return [dict(row) for row in rows]

def generate_report():
    print("🏥 Generating Gemini AI Clinical Report...")

    today        = str(date.today())
    ward_summary = get_ward_summary()
    high_risk    = get_high_risk_patients()
    alerts       = get_recent_alerts()

    total_readings = sum(w.get("readings", 0) for w in ward_summary)
    total_critical = sum(w.get("critical", 0) for w in ward_summary)
    total_patients = sum(w.get("patients", 0) for w in ward_summary)

    prompt = f"""
You are an expert clinical data analyst reviewing
real-time patient monitoring data.

Date: {today}
Total readings today: {total_readings}
Total critical events: {total_critical}
Patients monitored: {total_patients}

WARD SUMMARY:
{json.dumps(ward_summary, indent=2, default=str)}

HIGH RISK PATIENTS (2+ critical events):
{json.dumps(high_risk, indent=2, default=str)}

RECENT CLINICAL ALERTS:
{json.dumps(alerts, indent=2, default=str)}

Provide a concise clinical operations report with:

1. OVERALL STATUS (Stable/Elevated/Critical)
   One sentence summary

2. WARD ANALYSIS
   Which wards need immediate attention and why

3. HIGH RISK PATIENTS
   Top 3 patients requiring immediate review

4. ALERT PATTERNS
   Any systemic issues detected

5. RECOMMENDED ACTIONS
   Specific actions for clinical team (priority order)

6. PLAIN ENGLISH SUMMARY
   2-3 sentences for hospital administrators

Keep tone clinical and professional.
Be specific with numbers.
"""

    print("  → Sending to Gemini AI...")
    report_text = ask_gemini(prompt)

    if not report_text:
        report_text = f"""
1. OVERALL STATUS: Data collected successfully

2. WARD ANALYSIS:
{chr(10).join(f"   {w['ward']}: {w['readings']} readings, {w['critical']} critical events" for w in ward_summary)}

3. HIGH RISK PATIENTS:
{chr(10).join(f"   {p['patient_id']} ({p['ward']}): {p['critical_count']} critical events" for p in high_risk[:3]) if high_risk else "   None identified today"}

4. ALERT PATTERNS:
   Total alerts today: {len(alerts)}

5. RECOMMENDED ACTIONS:
   Monitor high-risk patients closely

6. SUMMARY:
   Patient monitoring pipeline running normally.
   {total_readings} vitals recorded across {total_patients} patients.
"""

    # Save to BigQuery
    row = {
        "report_id"     : str(uuid.uuid4()),
        "report_date"   : today,
        "report_text"   : report_text[:5000],
        "wards_analyzed": len(ward_summary),
        "critical_events": total_critical,
        "generated_at"  : datetime.now(timezone.utc).isoformat(),
    }

    try:
        BQ.insert_rows_json(
            f"{PROJECT_ID}.{DATASET}.gemini_reports",
            [row]
        )
        print("  ✅ Report saved to BigQuery!")
    except Exception as e:
        print(f"  ⚠️ Save error: {e}")

    print()
    print("=" * 55)
    print("🏥 GEMINI AI CLINICAL REPORT")
    print(f"   Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 55)
    print(report_text)
    print("=" * 55)

    # Save to file for GitHub artifact
    save_report_to_file(report_text, today)
    return report_text

if __name__ == "__main__":
    generate_report()


def save_report_to_file(report_text, date_str):
    """Save report to local file for GitHub artifact"""
    import os
    os.makedirs("reports", exist_ok=True)
    filename = f"reports/clinical_report_{date_str}.txt"

    content = f"""
{'='*55}
GEMINI AI CLINICAL REPORT
Generated : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} UTC
Project   : {PROJECT_ID}
{'='*55}

{report_text}

{'='*55}
END OF REPORT
{'='*55}
"""
    with open(filename, "w") as f:
        f.write(content)
    print(f"Report file saved: {filename}")
    return filename
