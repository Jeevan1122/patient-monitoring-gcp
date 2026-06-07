# Real-Time Patient Monitoring and Alert Pipeline

Real-time clinical monitoring platform processing 50 patients vitals every 2 seconds using GCP Pub/Sub, BigQuery, and Gemini AI — generating automated clinical reports daily via GitHub Actions.

## Live Results

- Patients monitored: 50
- Vitals per day: 1500+
- Clinical alerts: Real-time
- AI reports: Daily
- Automation: 100%

## Real Gemini AI Detection

OVERALL STATUS: ELEVATED

CRITICAL PATIENTS:
- P0043 (Oncology) - 14 critical events
- P0021 (Neurology) - 8 critical events
- P0019 (General) - SpO2 86.4%

PATTERNS DETECTED:
- SpO2 desaturation: 24 alerts
- Temperature spikes: 9 alerts
- BP anomalies: 9 alerts

## Architecture

Vitals Simulator (50 patients) → Google Cloud Pub/Sub → Stream Processor → BigQuery (6 tables) → Gemini AI Clinical Reporter → GitHub Actions (6 AM daily)

## Project Structure

- simulator/vitals_producer.py - 50 patients vitals simulator
- pipeline/stream_processor.py - Pub/Sub to BigQuery processor
- pipeline/gemini_reporter.py - AI clinical reports
- dbt/models/marts/ - 3 gold layer SQL models
- infra/create_tables.py - BigQuery setup
- .github/workflows/daily_pipeline.yml - 6 AM automation

## BigQuery Tables

- raw_vitals - All patient vitals
- lab_results - Lab test results
- ward_aggregates - 30-second window stats
- patient_risk_scores - Risk stratification
- clinical_alerts - Real-time alerts
- gemini_reports - AI clinical reports

## Critical Thresholds

- Heart Rate: 40 to 160 bpm
- SpO2: 92 to 100 percent
- Systolic BP: 80 to 180 mmHg
- Temperature: 35.5 to 39.5 Celsius

## Tech Stack

- Streaming: Google Cloud Pub/Sub
- Processing: Python stream processor
- Storage: BigQuery
- AI Reports: Google Gemini API
- Automation: GitHub Actions
- Language: Python 3.10

## Setup

git clone https://github.com/Jeevan1122/patient-monitoring-gcp.git
cd patient-monitoring-gcp
pip install -r requirements.txt
export GOOGLE_APPLICATION_CREDENTIALS=path/to/key.json
export GCP_PROJECT_ID=your-project-id
export GEMINI_API_KEY=your-gemini-key
python infra/create_tables.py
python pipeline/stream_processor.py
python simulator/vitals_producer.py

## GitHub Actions Secrets Required

- GCP_KEY: Service account JSON
- GEMINI_API_KEY: Google Gemini API key

Schedule: Runs at 6 AM UTC daily

## Author

Kodamati Jeevan Sai
Senior Data Engineer | GCP Certified | AWS Certified | MS CS
LinkedIn: https://linkedin.com/in/kodamati-jeevan-sai-4b5390195
GitHub: https://github.com/Jeevan1122
