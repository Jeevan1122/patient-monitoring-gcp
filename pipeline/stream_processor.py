"""
Patient Monitoring Stream Processor
Reads from Pub/Sub → saves to BigQuery
Generates clinical alerts in real-time
"""
import os
import json
import uuid
from datetime import datetime, timezone, timedelta
from collections import defaultdict
from dotenv import load_dotenv
from google.cloud import pubsub_v1
from google.cloud import bigquery

load_dotenv()

PROJECT_ID  = os.getenv("GCP_PROJECT_ID", "ecommerce-dashboard-497321")
DATASET     = "patient_monitoring"
BQ          = bigquery.Client(project=PROJECT_ID)
SUB_CLIENT  = pubsub_v1.SubscriberClient()

VITALS_SUB  = SUB_CLIENT.subscription_path(
    PROJECT_ID, "patient-vitals-sub")
LABS_SUB    = SUB_CLIENT.subscription_path(
    PROJECT_ID, "lab-results-sub")

RAW_VITALS   = f"{PROJECT_ID}.{DATASET}.raw_vitals"
LAB_RESULTS  = f"{PROJECT_ID}.{DATASET}.lab_results"
ALERTS_TABLE = f"{PROJECT_ID}.{DATASET}.clinical_alerts"
WARD_AGG     = f"{PROJECT_ID}.{DATASET}.ward_aggregates"

THRESHOLDS = {
    "heart_rate"   : {"low": 40,   "high": 160,  "unit": "bpm"},
    "spo2"         : {"low": 92,   "high": 100,  "unit": "%"},
    "systolic_bp"  : {"low": 80,   "high": 180,  "unit": "mmHg"},
    "temperature_c": {"low": 35.5, "high": 39.5, "unit": "°C"},
}

vitals_batch   = []
labs_batch     = []
ward_window    = defaultdict(list)
BATCH_SIZE     = 5

stats = {
    "vitals"  : 0,
    "labs"    : 0,
    "alerts"  : 0,
    "saved_bq": 0,
    "errors"  : 0,
}

def generate_alerts(vitals):
    alerts = []
    for metric, cfg in THRESHOLDS.items():
        val = vitals.get(metric)
        if val is None:
            continue
        if val < cfg["low"] or val > cfg["high"]:
            if val < cfg["low"]:
                msg = f"{metric} critically LOW: {val}{cfg['unit']}"
            else:
                msg = f"{metric} critically HIGH: {val}{cfg['unit']}"
            alerts.append({
                "alert_id"   : str(uuid.uuid4()),
                "patient_id" : vitals["patient_id"],
                "ward"       : vitals["ward"],
                "alert_type" : "VITAL_SIGN",
                "severity"   : "CRITICAL",
                "metric"     : metric,
                "value"      : float(val),
                "threshold"  : f"({cfg['low']}-{cfg['high']})",
                "message"    : msg,
                "detected_at": datetime.now(timezone.utc).isoformat(),
            })
    return alerts

def flush_vitals():
    global vitals_batch
    if not vitals_batch:
        return
    rows = []
    for v in vitals_batch:
        try:
            rows.append({
                "patient_id"   : str(v["patient_id"]),
                "ward"         : str(v["ward"]),
                "heart_rate"   : int(v["heart_rate"]),
                "systolic_bp"  : int(v["systolic_bp"]),
                "diastolic_bp" : int(v["diastolic_bp"]),
                "spo2"         : float(v["spo2"]),
                "temperature_c": float(v["temperature_c"]),
                "severity"     : str(v.get("severity", "NORMAL")),
                "alerts"       : str(v.get("alerts", "none")),
                "is_critical"  : bool(v.get("is_critical", False)),
                "recorded_at"  : str(v.get("recorded_at",
                    datetime.now(timezone.utc).isoformat())),
                "processed_at" : datetime.now(timezone.utc).isoformat(),
            })
        except Exception as e:
            print(f"  ⚠️ Row error: {e}", flush=True)

    try:
        errors = BQ.insert_rows_json(
            RAW_VITALS, rows,
            skip_invalid_rows=True,
            ignore_unknown_values=True
        )
        if errors:
            print(f"  ⚠️ BQ error: {errors[0]}", flush=True)
            stats["errors"] += 1
        else:
            stats["saved_bq"] += len(rows)
            print(f"  💾 Vitals saved: {len(rows)} "
                  f"| Total: {stats['saved_bq']}",
                  flush=True)
    except Exception as e:
        print(f"  ❌ BQ error: {e}", flush=True)
        stats["errors"] += 1
    vitals_batch = []

def flush_ward_aggregates():
    now = datetime.now(timezone.utc)
    win_start = (now - timedelta(seconds=30)).isoformat()
    rows = []
    for ward, readings in ward_window.items():
        if not readings:
            continue
        rows.append({
            "ward"           : ward,
            "avg_heart_rate" : round(sum(r["heart_rate"] for r in readings) / len(readings), 1),
            "avg_spo2"       : round(sum(r["spo2"] for r in readings) / len(readings), 2),
            "avg_temperature": round(sum(r["temperature_c"] for r in readings) / len(readings), 2),
            "critical_count" : sum(1 for r in readings if r.get("is_critical")),
            "total_readings" : len(readings),
            "window_start"   : win_start,
            "window_end"     : now.isoformat(),
        })
    if rows:
        try:
            BQ.insert_rows_json(WARD_AGG, rows)
            print(f"  📊 Ward aggregates: {len(rows)} wards",
                  flush=True)
        except Exception as e:
            print(f"  ⚠️ Ward agg error: {e}", flush=True)
    ward_window.clear()

def vitals_callback(message):
    global vitals_batch
    try:
        vitals = json.loads(message.data.decode("utf-8"))
        stats["vitals"] += 1

        icon = "🚨" if vitals.get("is_critical") else "💓"
        print(f"  {icon} #{stats['vitals']:5d} "
              f"| {vitals['patient_id']} "
              f"| {vitals['ward']:12s} "
              f"| HR:{vitals['heart_rate']:3d} "
              f"| SpO2:{vitals['spo2']:4.1f}% "
              f"| {vitals.get('severity','?')}",
              flush=True)

        # Generate + save clinical alerts
        alerts = generate_alerts(vitals)
        if alerts:
            stats["alerts"] += len(alerts)
            try:
                BQ.insert_rows_json(ALERTS_TABLE, alerts)
                for a in alerts:
                    print(f"  🔔 ALERT: {a['message']}",
                          flush=True)
            except Exception as e:
                print(f"  ⚠️ Alert error: {e}", flush=True)

        vitals_batch.append(vitals)
        ward_window[vitals["ward"]].append(vitals)

        if len(vitals_batch) >= BATCH_SIZE:
            flush_vitals()

        if stats["vitals"] % 50 == 0:
            flush_ward_aggregates()
            print(flush=True)
            print(f"  📈 vitals={stats['vitals']} "
                  f"saved={stats['saved_bq']} "
                  f"alerts={stats['alerts']}",
                  flush=True)
            print(flush=True)

        message.ack()
    except Exception as e:
        print(f"  ❌ Error: {e}", flush=True)
        message.nack()

def labs_callback(message):
    global labs_batch
    try:
        lab = json.loads(message.data.decode("utf-8"))
        stats["labs"] += 1

        flag = "🔴" if lab.get("flagged") else "🟢"
        print(f"  {flag} LAB  #{stats['labs']:4d} "
              f"| {lab['patient_id']} "
              f"| {lab['test_type']:12s} "
              f"| {lab['value']:5.2f} {lab['unit']}",
              flush=True)

        row = {
            "patient_id" : str(lab["patient_id"]),
            "test_type"  : str(lab["test_type"]),
            "value"      : float(lab["value"]),
            "unit"       : str(lab["unit"]),
            "flagged"    : bool(lab.get("flagged", False)),
            "recorded_at": str(lab.get("recorded_at",
                datetime.now(timezone.utc).isoformat())),
            "processed_at": datetime.now(timezone.utc).isoformat(),
        }
        BQ.insert_rows_json(LAB_RESULTS, [row])
        message.ack()
    except Exception as e:
        print(f"  ❌ Lab error: {e}", flush=True)
        message.nack()

def main():
    print("=" * 55, flush=True)
    print("  PATIENT MONITORING STREAM PROCESSOR", flush=True)
    print(f"  Project : {PROJECT_ID}", flush=True)
    print(f"  Dataset : {DATASET}", flush=True)
    print("=" * 55, flush=True)
    print(flush=True)
    print("  Listening... Ctrl+C to stop", flush=True)
    print(flush=True)

    vitals_stream = SUB_CLIENT.subscribe(
        VITALS_SUB, callback=vitals_callback)
    labs_stream   = SUB_CLIENT.subscribe(
        LABS_SUB,   callback=labs_callback)

    print(f"  ✅ Listening: patient-vitals-sub", flush=True)
    print(f"  ✅ Listening: lab-results-sub", flush=True)
    print(flush=True)

    try:
        vitals_stream.result(timeout=3600)
    except KeyboardInterrupt:
        vitals_stream.cancel()
        labs_stream.cancel()
        vitals_stream.result()
        flush_vitals()
        flush_ward_aggregates()
        print(flush=True)
        print("=" * 55, flush=True)
        print(f"  Vitals  : {stats['vitals']}", flush=True)
        print(f"  Labs    : {stats['labs']}", flush=True)
        print(f"  Alerts  : {stats['alerts']}", flush=True)
        print(f"  Saved BQ: {stats['saved_bq']}", flush=True)
        print("=" * 55, flush=True)

if __name__ == "__main__":
    main()
