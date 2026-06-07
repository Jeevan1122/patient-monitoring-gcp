-- Patient risk scoring based on vitals
SELECT
    patient_id,
    COUNT(*)                                AS total_readings,
    COUNTIF(severity = 'CRITICAL')          AS critical_count,
    MAX(heart_rate)                         AS max_hr,
    MIN(spo2)                               AS min_spo2,
    MAX(temperature_c)                      AS max_temp,
    MAX(systolic_bp)                        AS max_systolic,
    ROUND(
        COUNTIF(severity = 'CRITICAL') * 100.0
        / COUNT(*), 2
    )                                       AS risk_score,
    CASE
        WHEN COUNTIF(severity = 'CRITICAL') >= 5 THEN 'HIGH'
        WHEN COUNTIF(severity = 'CRITICAL') >= 2 THEN 'MEDIUM'
        ELSE 'LOW'
    END                                     AS risk_tier,
    MAX(recorded_at)                        AS last_reading,
    ANY_VALUE(ward)                         AS ward
FROM `ecommerce-dashboard-497321.patient_monitoring.raw_vitals`
WHERE DATE(recorded_at) = CURRENT_DATE()
GROUP BY patient_id
ORDER BY risk_score DESC
