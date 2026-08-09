"""
Stage 1A - IoT Sensor Simulator
Smart City Air Quality Monitoring System

Simulates 10 IoT sensors across 5 Pakistani cities, generating one
reading per sensor every 10 seconds. Saves to CSV and inserts into
Snowflake RAW.IOT_READINGS table.
"""

import csv
import math
import os
import random
import time
from datetime import datetime, timezone

from dotenv import load_dotenv
import snowflake.connector

load_dotenv()  # reads .env file for Snowflake credentials

# ---------------------------------------------------------------------------
# Sensor Network (from spec table)
# ---------------------------------------------------------------------------
SENSORS = [
    {"sensor_id": "PKS_KHI_IND_01", "city": "Karachi",   "zone_type": "industrial", "base_pollution": "High"},
    {"sensor_id": "PKS_KHI_TRF_02", "city": "Karachi",   "zone_type": "traffic",    "base_pollution": "Medium-High"},
    {"sensor_id": "PKS_LHR_RES_01", "city": "Lahore",    "zone_type": "residential","base_pollution": "Medium"},
    {"sensor_id": "PKS_LHR_IND_02", "city": "Lahore",    "zone_type": "industrial", "base_pollution": "High"},
    {"sensor_id": "PKS_ISB_PRK_01", "city": "Islamabad", "zone_type": "park",       "base_pollution": "Low"},
    {"sensor_id": "PKS_ISB_TRF_02", "city": "Islamabad", "zone_type": "traffic",    "base_pollution": "Medium-High"},
    {"sensor_id": "PKS_PEW_IND_01", "city": "Peshawar",  "zone_type": "industrial", "base_pollution": "High"},
    {"sensor_id": "PKS_PEW_RES_02", "city": "Peshawar",  "zone_type": "residential","base_pollution": "Medium"},
    {"sensor_id": "PKS_MUL_TRF_01", "city": "Multan",    "zone_type": "traffic",    "base_pollution": "Medium-High"},
    {"sensor_id": "PKS_MUL_PRK_02", "city": "Multan",    "zone_type": "park",       "base_pollution": "Low"},
]

# ---------------------------------------------------------------------------
# Zone-Based Base Values (Zone -> ranges)
# ---------------------------------------------------------------------------
ZONE_BASE_VALUES = {
    "industrial":  {"pm25": (80, 120), "co2": (600, 900), "temp": (30, 42)},
    "traffic":     {"pm25": (55, 80),  "co2": (500, 700), "temp": (28, 40)},
    "residential": {"pm25": (25, 50),  "co2": (420, 500), "temp": (25, 38)},
    "park":        {"pm25": (8, 20),   "co2": (400, 430), "temp": (22, 35)},
}

CSV_FILE = "iot_readings.csv"
CSV_HEADERS = [
    "sensor_id", "city", "zone_type", "pm25", "pm10", "co2_ppm",
    "temperature_c", "humidity_pct", "wind_speed_kmh", "aqi_value",
    "severity", "recorded_at",
]


# ---------------------------------------------------------------------------
# AQI Calculation (EPA Standard breakpoints)
# ---------------------------------------------------------------------------
AQI_BREAKPOINTS = [
    # (C_lo, C_hi, I_lo, I_hi, severity_label)
    (0.0, 12.0, 0, 50, "GOOD"),
    (12.1, 35.4, 51, 100, "MODERATE"),
    (35.5, 55.4, 101, 150, "UNHEALTHY FOR SENSITIVE"),
    (55.5, 150.4, 151, 200, "UNHEALTHY"),
    (150.5, 250.4, 201, 300, "VERY UNHEALTHY"),
    (250.5, 500.4, 301, 500, "HAZARDOUS"),
]


def calculate_aqi(pm25: float):
    """EPA formula: AQI = ((I_hi - I_lo)/(C_hi - C_lo)) * (PM2.5 - C_lo) + I_lo"""
    # Clamp pm25 into valid range
    pm25 = max(0.0, min(pm25, 500.4))

    for c_lo, c_hi, i_lo, i_hi, severity in AQI_BREAKPOINTS:
        if c_lo <= pm25 <= c_hi:
            aqi = ((i_hi - i_lo) / (c_hi - c_lo)) * (pm25 - c_lo) + i_lo
            return round(aqi, 1), severity

    # Fallback (shouldn't hit given clamp above)
    return 500.0, "HAZARDOUS"


def time_of_day_multiplier(hour: int) -> float:
    """Peaks at 8am and 6pm: 1.0 + 0.3 * sin((hour - 8) * pi / 12)"""
    return 1.0 + 0.3 * math.sin((hour - 8) * math.pi / 12)


def generate_reading(sensor: dict, now: datetime) -> dict:
    zone = sensor["zone_type"]
    base = ZONE_BASE_VALUES[zone]

    tod_mult = time_of_day_multiplier(now.hour)

    # Base pm25 with time-of-day effect
    pm25_base = random.uniform(*base["pm25"]) * tod_mult
    # +-15% random noise
    pm25 = pm25_base * random.uniform(0.85, 1.15)

    # 15% chance of anomaly spike: multiply by 2.5-4.0x
    if random.random() < 0.15:
        pm25 *= random.uniform(2.5, 4.0)

    pm25 = round(max(0.0, min(pm25, 500.0)), 2)

    # pm10 must always be >= pm25
    pm10 = round(pm25 + random.uniform(5, 40), 2)
    pm10 = min(pm10, 600.0)

    co2_base = random.uniform(*base["co2"]) * tod_mult
    co2_ppm = round(max(400.0, min(co2_base * random.uniform(0.85, 1.15), 2000.0)), 1)

    temp_base = random.uniform(*base["temp"])
    temperature_c = round(max(15.0, min(temp_base * random.uniform(0.95, 1.05), 45.0)), 1)

    humidity_pct = round(random.uniform(10, 90), 1)
    wind_speed_kmh = round(random.uniform(0, 60), 1)

    aqi_value, severity = calculate_aqi(pm25)

    return {
        "sensor_id": sensor["sensor_id"],
        "city": sensor["city"],
        "zone_type": zone,
        "pm25": pm25,
        "pm10": pm10,
        "co2_ppm": co2_ppm,
        "temperature_c": temperature_c,
        "humidity_pct": humidity_pct,
        "wind_speed_kmh": wind_speed_kmh,
        "aqi_value": aqi_value,
        "severity": severity,
        "recorded_at": now.isoformat(),
    }


def ensure_csv_header():
    file_exists = os.path.isfile(CSV_FILE)
    if not file_exists:
        with open(CSV_FILE, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=CSV_HEADERS)
            writer.writeheader()


def save_to_csv(readings: list):
    with open(CSV_FILE, "a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_HEADERS)
        for r in readings:
            writer.writerow(r)


# ---------------------------------------------------------------------------
# Snowflake insert (uncomment/config once Stage 3 tables exist)
# ---------------------------------------------------------------------------
_SNOWFLAKE_CONN = None  # reused across the whole simulator run


def get_snowflake_connection():
    global _SNOWFLAKE_CONN
    if _SNOWFLAKE_CONN is None:
        _SNOWFLAKE_CONN = snowflake.connector.connect(
            user=os.environ["SNOWFLAKE_USER"],
            password=os.environ["SNOWFLAKE_PASSWORD"],
            account=os.environ["SNOWFLAKE_ACCOUNT"],
            warehouse=os.environ["SNOWFLAKE_WAREHOUSE"],
            database="SMART_CITY_AQI",
            schema="RAW",
        )
    return _SNOWFLAKE_CONN


def insert_into_snowflake(readings: list):
    """Inserts a batch of readings into RAW.IOT_READINGS (see snowflake_schema.sql)."""
    conn = get_snowflake_connection()
    cs = conn.cursor()
    try:
        insert_sql = """
            INSERT INTO RAW.IOT_READINGS
            (sensor_id, city, zone_type, pm25, pm10, co2_ppm, temperature_c,
             humidity_pct, wind_speed_kmh, aqi_value, severity, recorded_at)
            VALUES (%(sensor_id)s, %(city)s, %(zone_type)s, %(pm25)s, %(pm10)s,
                    %(co2_ppm)s, %(temperature_c)s, %(humidity_pct)s,
                    %(wind_speed_kmh)s, %(aqi_value)s, %(severity)s, %(recorded_at)s)
        """
        cs.executemany(insert_sql, readings)
        conn.commit()
    finally:
        cs.close()


def run_simulator(duration_minutes: int = 30, interval_seconds: int = 10):
    ensure_csv_header()
    end_time = time.time() + duration_minutes * 60
    loop_count = 0

    print(f"Starting IoT simulator for {duration_minutes} minutes "
          f"({len(SENSORS)} sensors, one reading every {interval_seconds}s)...")

    while time.time() < end_time:
        now = datetime.now(timezone.utc)
        readings = [generate_reading(sensor, now) for sensor in SENSORS]

        # Print UNHEALTHY / HAZARDOUS readings to console
        for r in readings:
            if r["severity"] in ("UNHEALTHY", "VERY UNHEALTHY", "HAZARDOUS"):
                print(f"[ALERT] {r['recorded_at']} | {r['sensor_id']} ({r['city']}) "
                      f"| PM2.5={r['pm25']} | AQI={r['aqi_value']} | {r['severity']}")

        save_to_csv(readings)
        insert_into_snowflake(readings)  # no-op until Snowflake is configured

        loop_count += 1
        print(f"Loop {loop_count}: saved {len(readings)} readings at {now.isoformat()}")

        time.sleep(interval_seconds)

    if _SNOWFLAKE_CONN is not None:
        _SNOWFLAKE_CONN.close()

    print("Simulator finished.")


if __name__ == "__main__":
    # Run for 30 minutes as required by the hackathon spec.
    # For quick local testing, pass a smaller duration, e.g. run_simulator(duration_minutes=1)
    run_simulator(duration_minutes=30, interval_seconds=10)