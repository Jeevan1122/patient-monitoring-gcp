-- Ward-level KPIs for clinical operations
SELECT
    ward,
    COUNT(DISTINCT patient_id)              AS active_patients,
    COUNT(*)                                AS total_readings,
    COUNTIF(severity = 'CRITICAL')          AS critical_events,
    ROUND(
        COUNTIF(severity = 'CRITICAL') * 100.0
        / COUNT(*), 2
    )                                       AS critical_rate_pct,
    ROUND(AVG(spo2), 2)                     AS avg_spo2,
    ROUND(AVG(heart_rate), 1)               AS avg_heart_rate,
    ROUND(AVG(temperature_c), 2)            AS avg_temp,
    MIN(spo2)                               AS worst_spo2,
    MAX(heart_rate)                         AS peak_heart_rate,
    MAX(recorded_at)                        AS last_activity
FROM `ecommerce-dashboard-497321.patient_monitoring.raw_vitals`
WHERE DATE(recorded_at) = CURRENT_DATE()
GROUP BY ward
ORDER BY critical_events DESC
