USE ROLE SYSADMIN
USE WAREHOUSE COMPUTE_WH

-- =============================================================================
-- Stage 3 - Snowflake Schema (Medallion Architecture)
-- Smart City Air Quality Monitoring System
-- Run this whole script once in your Snowflake worksheet before loading data.
-- =============================================================================
 
-- -----------------------------------------------------------------------------
-- Database & Schema Setup
-- -----------------------------------------------------------------------------
CREATE DATABASE IF NOT EXISTS SMART_CITY_AQI;
 
CREATE SCHEMA IF NOT EXISTS SMART_CITY_AQI.RAW;        -- Bronze
CREATE SCHEMA IF NOT EXISTS SMART_CITY_AQI.CLEAN;      -- Silver
CREATE SCHEMA IF NOT EXISTS SMART_CITY_AQI.ANALYTICS;  -- Gold
 
USE DATABASE SMART_CITY_AQI;
 
-- -----------------------------------------------------------------------------
-- BRONZE - Raw Data As-Is
-- -----------------------------------------------------------------------------
CREATE OR REPLACE TABLE RAW.IOT_READINGS (
    reading_id      NUMBER AUTOINCREMENT PRIMARY KEY,
    sensor_id       VARCHAR(30),
    city            VARCHAR(100),
    zone_type       VARCHAR(30),
    pm25            FLOAT,
    pm10            FLOAT,
    co2_ppm         FLOAT,
    temperature_c   FLOAT,
    humidity_pct    FLOAT,
    wind_speed_kmh  FLOAT,
    aqi_value       FLOAT,
    severity        VARCHAR(30),
    recorded_at     TIMESTAMP_NTZ,
    ingested_at     TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);
 
CREATE OR REPLACE TABLE RAW.OPENAQ_RAW (
    raw_id          NUMBER AUTOINCREMENT PRIMARY KEY,
    location_id     INTEGER,          -- OpenAQ station ID
    station_name    VARCHAR(200),
    city            VARCHAR(100),
    country_code    VARCHAR(5),
    latitude        FLOAT,
    longitude       FLOAT,
    pollutant_type  VARCHAR(20),      -- pm25 / pm10 / co2
    pollutant_value FLOAT,
    unit            VARCHAR(20),
    recorded_at     TIMESTAMP_NTZ,
    ingested_at     TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);
 
-- -----------------------------------------------------------------------------
-- SILVER - Validated & Enriched
-- -----------------------------------------------------------------------------
CREATE OR REPLACE TABLE CLEAN.AQI_CLEAN (
    clean_id        NUMBER AUTOINCREMENT PRIMARY KEY,
    source          VARCHAR(20),      -- iot_simulator OR openaq_v3
    city            VARCHAR(100),
    sensor_id       VARCHAR(30),      -- NULL for OpenAQ rows
    pm25            FLOAT,
    pm10            FLOAT,
    co2_ppm         FLOAT,
    aqi_value       FLOAT,
    aqi_category    VARCHAR(40),      -- Good / Moderate / Unhealthy etc.
    health_risk     VARCHAR(10),      -- LOW / MEDIUM / HIGH / CRITICAL
    latitude        FLOAT,
    longitude       FLOAT,
    recorded_at     TIMESTAMP_NTZ,
    processed_at    TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);
 
-- -----------------------------------------------------------------------------
-- GOLD - Daily Aggregates
-- -----------------------------------------------------------------------------
CREATE OR REPLACE TABLE ANALYTICS.CITY_DAILY (
    daily_id        NUMBER AUTOINCREMENT PRIMARY KEY,
    city            VARCHAR(100),
    report_date     DATE,
    avg_aqi         FLOAT,
    max_aqi         FLOAT,
    min_aqi         FLOAT,
    avg_pm25        FLOAT,
    avg_co2         FLOAT,
    dominant_risk   VARCHAR(10),      -- most common health_risk of the day
    reading_count   NUMBER,           -- total rows from both sources
    created_at      TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);
 
-- =============================================================================
-- GOLD LAYER POPULATION - run after CLEAN.AQI_CLEAN has data for the day
-- (schedule this daily via a Snowflake TASK, or run manually)
-- =============================================================================
INSERT INTO ANALYTICS.CITY_DAILY
    (city, report_date, avg_aqi, max_aqi, min_aqi, avg_pm25, avg_co2, dominant_risk, reading_count)
WITH daily_stats AS (
    SELECT
        city,
        CAST(recorded_at AS DATE) AS report_date,
        AVG(aqi_value)  AS avg_aqi,
        MAX(aqi_value)  AS max_aqi,
        MIN(aqi_value)  AS min_aqi,
        AVG(pm25)       AS avg_pm25,
        AVG(co2_ppm)    AS avg_co2,
        COUNT(*)        AS reading_count
    FROM CLEAN.AQI_CLEAN
    WHERE CAST(recorded_at AS DATE) = CURRENT_DATE()
    GROUP BY city, CAST(recorded_at AS DATE)
),
risk_counts AS (
    SELECT
        city,
        CAST(recorded_at AS DATE) AS report_date,
        health_risk,
        COUNT(*) AS risk_count,
        ROW_NUMBER() OVER (
            PARTITION BY city, CAST(recorded_at AS DATE)
            ORDER BY COUNT(*) DESC
        ) AS rn
    FROM CLEAN.AQI_CLEAN
    WHERE CAST(recorded_at AS DATE) = CURRENT_DATE()
      AND health_risk IS NOT NULL
    GROUP BY city, CAST(recorded_at AS DATE), health_risk
)
SELECT
    ds.city,
    ds.report_date,
    ds.avg_aqi,
    ds.max_aqi,
    ds.min_aqi,
    ds.avg_pm25,
    ds.avg_co2,
    rc.health_risk AS dominant_risk,
    ds.reading_count
FROM daily_stats ds
LEFT JOIN risk_counts rc
    ON ds.city = rc.city
   AND ds.report_date = rc.report_date
   AND rc.rn = 1;
 
-- =============================================================================
-- Optional: automate the Gold refresh with a daily Snowflake TASK
-- =============================================================================
-- CREATE OR REPLACE TASK ANALYTICS.REFRESH_CITY_DAILY
--     WAREHOUSE = <your_warehouse>
--     SCHEDULE = 'USING CRON 0 1 * * * Asia/Karachi'  -- runs daily at 1am PKT
-- AS
--     INSERT INTO ANALYTICS.CITY_DAILY (...) SELECT ... ;  -- paste query above
--
-- ALTER TASK ANALYTICS.REFRESH_CITY_DAILY RESUME;

-------------------------------------------------------------------------------
SELECT COUNT(*) AS total_rows, MAX(ingested_at) AS last_insert
FROM SMART_CITY_AQI.RAW.IOT_READINGS;


SELECT COUNT(*) AS total_rows,
       source,
       COUNT(*) AS rows_per_source
FROM SMART_CITY_AQI.CLEAN.AQI_CLEAN
GROUP BY source;

SELECT * FROM SMART_CITY_AQI.ANALYTICS.CITY_DAILY;



TRUNCATE TABLE SMART_CITY_AQI.CLEAN.AQI_CLEAN;

SELECT DISTINCT CAST(recorded_at AS DATE) AS record_date, COUNT(*) AS cnt
FROM SMART_CITY_AQI.CLEAN.AQI_CLEAN
GROUP BY record_date
ORDER BY record_date;
--------------------------------------------------------------

TRUNCATE TABLE ANALYTICS.CITY_DAILY;

INSERT INTO ANALYTICS.CITY_DAILY
    (city, report_date, avg_aqi, max_aqi, min_aqi, avg_pm25, avg_co2, dominant_risk, reading_count)
WITH daily_stats AS (
    SELECT city, CAST(recorded_at AS DATE) AS report_date,
        AVG(aqi_value) AS avg_aqi, MAX(aqi_value) AS max_aqi, MIN(aqi_value) AS min_aqi,
        AVG(pm25) AS avg_pm25, AVG(co2_ppm) AS avg_co2, COUNT(*) AS reading_count
    FROM CLEAN.AQI_CLEAN
    GROUP BY city, CAST(recorded_at AS DATE)
),
risk_counts AS (
    SELECT city, CAST(recorded_at AS DATE) AS report_date, health_risk, COUNT(*) AS risk_count,
        ROW_NUMBER() OVER (PARTITION BY city, CAST(recorded_at AS DATE) ORDER BY COUNT(*) DESC) AS rn
    FROM CLEAN.AQI_CLEAN
    WHERE health_risk IS NOT NULL
    GROUP BY city, CAST(recorded_at AS DATE), health_risk
)
SELECT ds.city, ds.report_date, ds.avg_aqi, ds.max_aqi, ds.min_aqi, ds.avg_pm25, ds.avg_co2,
    rc.health_risk AS dominant_risk, ds.reading_count
FROM daily_stats ds
LEFT JOIN risk_counts rc ON ds.city = rc.city AND ds.report_date = rc.report_date AND rc.rn = 1;

SELECT * FROM SMART_CITY_AQI.ANALYTICS.CITY_DAILY ORDER BY report_date DESC;