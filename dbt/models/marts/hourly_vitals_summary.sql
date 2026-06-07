-- Hourly vitals summary by ward
SELECT
    DATE_TRUNC(recorded_at, HOUR)           AS hour,
    ward,
    COUNT(*)                                AS total_readings,
    ROUND(AVG(heart_rate), 1)               AS avg_heart_rate,
    ROUND(AVG(spo2), 2)                     AS avg_spo2,
    ROUND(AVG(temperature_c), 2)            AS avg_temp,
    COUNTIF(severity = 'CRITICAL')          AS critical_events,
    ROUND(
        COUNTIF(severity = 'CRITICAL') * 100.0
        / COUNT(*), 2
    )                                       AS critical_pct,
    MIN(spo2)                               AS min_spo2,
    MAX(heart_rate)                         AS max_heart_rate
FROM `ecommerce-dashboard-497321.patient_monitoring.raw_vitals`
WHERE DATE(recorded_at) >= DATE_SUB(CURRENT_DATE(), INTERVAL 7 DAY)
GROUP BY 1, 2
ORDER BY hour DESC, critical_events DESC
