"""
Real-Time Patient Vitals Simulator
Publishes vitals + lab results to Pub/Sub
50 patients · 5 wards · critical events 5%
"""
import os
import json
import time
import random
import uuid
from datetime import datetime
from dotenv import load_dotenv
from google.cloud import pubsub_v1

load_dotenv()

PROJECT_ID  = os.getenv("GCP_PROJECT_ID", "ecommerce-dashboard-497321")
publisher   = pubsub_v1.PublisherClient()

VITALS_TOPIC = publisher.topic_path(PROJECT_ID, "patient-vitals")
LABS_TOPIC   = publisher.topic_path(PROJECT_ID, "lab-results")

PATIENTS = [f"P{str(i).zfill(4)}" for i in range(1, 51)]
WARDS    = ["ICU", "Cardiology", "General", "Oncology", "Neurology"]
WARD_MAP = {p: random.choice(WARDS) for p in PATIENTS}

CRITICAL_THRESHOLDS = {
    "heart_rate"   : (40, 160),
    "spo2"         : (92, 100),
    "systolic_bp"  : (80, 180),
    "temperature_c": (35.5, 39.5),
}

def compute_severity(vitals):
    alerts = []
    for metric, (low, high) in CRITICAL_THRESHOLDS.items():
        val = vitals.get(metric, 0)
        if val < low or val > high:
            alerts.append(f"{metric}={val}")
    return "CRITICAL" if alerts else "NORMAL", alerts

def generate_vitals(patient_id, ward):
    critical = random.random() < 0.05
    vitals = {
        "patient_id"   : patient_id,
        "ward"         : ward,
        "heart_rate"   : random.randint(30, 180)
                         if critical else random.randint(60, 100),
        "systolic_bp"  : random.randint(70, 200)
                         if critical else random.randint(110, 130),
        "diastolic_bp" : random.randint(40, 120)
                         if critical else random.randint(70, 85),
        "spo2"         : round(random.uniform(85, 94)
                         if critical else random.uniform(96, 100), 1),
        "temperature_c": round(random.uniform(35.0, 40.5)
                         if critical else random.uniform(36.4, 37.2), 1),
        "is_critical"  : critical,
        "recorded_at"  : datetime.utcnow().isoformat(),
        "processed_at" : datetime.utcnow().isoformat(),
    }
    severity, alerts = compute_severity(vitals)
    vitals["severity"] = severity
    vitals["alerts"]   = ", ".join(alerts) if alerts else "none"
    return vitals

def generate_lab(patient_id):
    return {
        "patient_id" : patient_id,
        "test_type"  : random.choice([
            "CBC", "glucose", "creatinine",
            "troponin", "HbA1c", "WBC"
        ]),
        "value"      : round(random.uniform(0.5, 15.0), 2),
        "unit"       : random.choice([
            "mg/dL", "mmol/L", "g/dL", "U/L"
        ]),
        "flagged"    : random.random() < 0.1,
        "recorded_at": datetime.utcnow().isoformat(),
        "processed_at": datetime.utcnow().isoformat(),
    }

def publish(topic, payload):
    try:
        msg = json.dumps(payload).encode("utf-8")
        publisher.publish(topic, msg)
    except Exception as e:
        print(f"  ⚠️ Publish error: {e}", flush=True)

def main():
    print("=" * 55, flush=True)
    print("  PATIENT VITALS SIMULATOR", flush=True)
    print(f"  Project  : {PROJECT_ID}", flush=True)
    print(f"  Patients : {len(PATIENTS)}", flush=True)
    print(f"  Wards    : {WARDS}", flush=True)
    print("=" * 55, flush=True)
    print(flush=True)
    print("  Publishing vitals... Ctrl+C to stop", flush=True)
    print(flush=True)

    tick     = 0
    critical = 0
    labs     = 0

    try:
        while True:
            tick += 1
            batch = random.sample(PATIENTS, 10)

            for patient_id in batch:
                ward   = WARD_MAP[patient_id]
                vitals = generate_vitals(patient_id, ward)
                publish(VITALS_TOPIC, vitals)

                icon = "🚨" if vitals["is_critical"] else "💓"
                if vitals["is_critical"]:
                    critical += 1

                print(f"  {icon} {patient_id} | {ward:12s} "
                      f"| HR:{vitals['heart_rate']:3d} "
                      f"| SpO2:{vitals['spo2']:5.1f}% "
                      f"| {vitals['severity']}",
                      flush=True)

                # Labs 10% of time
                if random.random() < 0.1:
                    lab = generate_lab(patient_id)
                    publish(LABS_TOPIC, lab)
                    labs += 1
                    flag = "🔴" if lab["flagged"] else "🟢"
                    print(f"  {flag} LAB  {patient_id} "
                          f"| {lab['test_type']:12s} "
                          f"| {lab['value']:5.2f} {lab['unit']}",
                          flush=True)

            if tick % 10 == 0:
                print(flush=True)
                print(f"  📊 Tick {tick} | "
                      f"Critical: {critical} | "
                      f"Labs: {labs}",
                      flush=True)
                print(flush=True)

            time.sleep(2)

    except KeyboardInterrupt:
        print(flush=True)
        print("=" * 55, flush=True)
        print(f"  Ticks    : {tick}", flush=True)
        print(f"  Critical : {critical}", flush=True)
        print(f"  Labs     : {labs}", flush=True)
        print("=" * 55, flush=True)

if __name__ == "__main__":
    main()
