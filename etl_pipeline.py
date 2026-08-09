"""
Stage 2 - Python ETL Pipeline
Smart City Air Quality Monitoring System

Combines IoT CSV + OpenAQ CSV, cleans/validates/transforms both sources,
and loads the results into Snowflake:
  RAW.IOT_READINGS / RAW.OPENAQ_RAW  ->  CLEAN.AQI_CLEAN

Uses pandas (swap for polars if you prefer - same logic applies).
"""

import os
from datetime import datetime, timezone

import pandas as pd
from dotenv import load_dotenv
import snowflake.connector
from snowflake.connector.pandas_tools import write_pandas

load_dotenv()  # reads .env file for Snowflake credentials

IOT_CSV = "iot_readings.csv"
OPENAQ_CSV = "openaq_readings.csv"

# ---------------------------------------------------------------------------
# EPA AQI category breakpoints (PM2.5-based), matching the simulator's table
# ---------------------------------------------------------------------------
AQI_CATEGORY_BREAKPOINTS = [
    (0.0, 12.0, "Good"),
    (12.1, 35.4, "Moderate"),
    (35.5, 55.4, "Unhealthy for Sensitive"),
    (55.5, 150.4, "Unhealthy"),
    (150.5, 250.4, "Very Unhealthy"),
    (250.5, 500.4, "Hazardous"),
]

HEALTH_RISK_MAP = {
    "Good": "LOW",
    "Moderate": "LOW",
    "Unhealthy for Sensitive": "MEDIUM",
    "Unhealthy": "HIGH",
    "Very Unhealthy": "HIGH",
    "Hazardous": "CRITICAL",
}


def aqi_category_from_pm25(pm25: float) -> str:
    for c_lo, c_hi, label in AQI_CATEGORY_BREAKPOINTS:
        if c_lo <= pm25 <= c_hi:
            return label
    return "Hazardous"


# ---------------------------------------------------------------------------
# IoT transform
# ---------------------------------------------------------------------------
def transform_iot(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    # Drop rows where pm25 or aqi_value is null
    df = df.dropna(subset=["pm25", "aqi_value"])

    # Validate ranges
    df = df[(df["pm25"] >= 0) & (df["pm25"] <= 500)]
    df = df[(df["co2_ppm"] >= 400) & (df["co2_ppm"] <= 2000)]
    df = df[(df["humidity_pct"] >= 0) & (df["humidity_pct"] <= 100)]

    # Add aqi_category using EPA breakpoints
    df["aqi_category"] = df["pm25"].apply(aqi_category_from_pm25)

    # Add health_risk
    df["health_risk"] = df["aqi_category"].map(HEALTH_RISK_MAP)

    # Deduplicate on (sensor_id, recorded_at)
    df = df.drop_duplicates(subset=["sensor_id", "recorded_at"])

    # Add processed_at timestamp
    df["processed_at"] = datetime.now(timezone.utc).isoformat()

    # Add source column + null lat/long (IoT sensors don't carry coordinates here)
    df["source"] = "iot_simulator"

    return df


# ---------------------------------------------------------------------------
# OpenAQ transform
# ---------------------------------------------------------------------------
def transform_openaq(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    # Filter to pm25 and pm10 parameters only
    df = df[df["pollutant_type"].isin(["pm25", "pm10"])]

    # Convert recorded_at to UTC timezone
    df["recorded_at"] = pd.to_datetime(df["recorded_at"], utc=True, errors="coerce")
    df = df.dropna(subset=["recorded_at"])

    # Drop rows where pollutant_value <= 0
    df = df[df["pollutant_value"] > 0]

    # Add source column
    df["source"] = "openaq_v3"

    # Add country_code = "PK" (in case missing)
    df["country_code"] = "PK"

    return df


# ---------------------------------------------------------------------------
# Merge IoT + OpenAQ into the CLEAN.AQI_CLEAN shape
# ---------------------------------------------------------------------------
def build_clean_table(iot_clean: pd.DataFrame, openaq_clean: pd.DataFrame) -> pd.DataFrame:
    iot_rows = pd.DataFrame({
        "source": iot_clean["source"],
        "city": iot_clean["city"],
        "sensor_id": iot_clean["sensor_id"],
        "pm25": iot_clean["pm25"],
        "pm10": iot_clean["pm10"],
        "co2_ppm": iot_clean["co2_ppm"],
        "aqi_value": iot_clean["aqi_value"],
        "aqi_category": iot_clean["aqi_category"],
        "health_risk": iot_clean["health_risk"],
        "latitude": float("nan"),
        "longitude": float("nan"),
        "recorded_at": pd.to_datetime(iot_clean["recorded_at"], utc=True, errors="coerce"),
        "processed_at": iot_clean["processed_at"],
    })

    # OpenAQ rows only have pm25 OR pm10 per row (long format) -> compute AQI from pm25 rows,
    # keep pm10-only rows with aqi fields null since AQI needs pm25.
    pm25_rows = openaq_clean[openaq_clean["pollutant_type"] == "pm25"].copy()
    pm25_rows["aqi_category"] = pm25_rows["pollutant_value"].apply(aqi_category_from_pm25)
    pm25_rows["health_risk"] = pm25_rows["aqi_category"].map(HEALTH_RISK_MAP)

    openaq_rows = pd.DataFrame({
        "source": openaq_clean["source"],
        "city": openaq_clean["city"],
        "sensor_id": pd.NA,  # NULL for OpenAQ rows per spec
        "pm25": openaq_clean.apply(
            lambda r: r["pollutant_value"] if r["pollutant_type"] == "pm25" else float("nan"), axis=1),
        "pm10": openaq_clean.apply(
            lambda r: r["pollutant_value"] if r["pollutant_type"] == "pm10" else float("nan"), axis=1),
        "co2_ppm": float("nan"),
        "aqi_value": float("nan"),
        "aqi_category": pd.NA,
        "health_risk": pd.NA,
        "latitude": openaq_clean["latitude"],
        "longitude": openaq_clean["longitude"],
        "recorded_at": openaq_clean["recorded_at"],
        "processed_at": datetime.now(timezone.utc).isoformat(),
    })
    # Fill in aqi_category/health_risk for the pm25 rows specifically
    openaq_rows.loc[pm25_rows.index, "aqi_category"] = pm25_rows["aqi_category"]
    openaq_rows.loc[pm25_rows.index, "health_risk"] = pm25_rows["health_risk"]

    clean = pd.concat([iot_rows, openaq_rows], ignore_index=True)
    clean["processed_at"] = pd.to_datetime(clean["processed_at"], utc=True, errors="coerce")
    return clean


# ---------------------------------------------------------------------------
# Snowflake load (uncomment once Stage 3 tables exist)
# ---------------------------------------------------------------------------
def load_to_snowflake(clean_df: pd.DataFrame):
    """Loads the cleaned dataframe into CLEAN.AQI_CLEAN (see snowflake_schema.sql)."""
    conn = snowflake.connector.connect(
        user=os.environ["SNOWFLAKE_USER"],
        password=os.environ["SNOWFLAKE_PASSWORD"],
        account=os.environ["SNOWFLAKE_ACCOUNT"],
        warehouse=os.environ["SNOWFLAKE_WAREHOUSE"],
        database="SMART_CITY_AQI",
        schema="CLEAN",
    )
    try:
        # write_pandas expects UPPERCASE column names to match the Snowflake table
        upload_df = clean_df.copy()
        upload_df.columns = [c.upper() for c in upload_df.columns]
        success, nchunks, nrows, _ = write_pandas(conn, upload_df, "AQI_CLEAN", use_logical_type=True)
        print(f"Loaded {nrows} rows into CLEAN.AQI_CLEAN (success={success})")
    finally:
        conn.close()


def run_etl():
    if not os.path.exists(IOT_CSV):
        raise FileNotFoundError(f"{IOT_CSV} not found - run iot_simulator.py first.")
    if not os.path.exists(OPENAQ_CSV):
        raise FileNotFoundError(f"{OPENAQ_CSV} not found - run openaq_fetcher.py first.")

    iot_raw = pd.read_csv(IOT_CSV, encoding="utf-8")
    openaq_raw = pd.read_csv(OPENAQ_CSV, encoding="utf-8")

    print(f"Loaded {len(iot_raw)} raw IoT rows, {len(openaq_raw)} raw OpenAQ rows.")

    iot_clean = transform_iot(iot_raw)
    openaq_clean = transform_openaq(openaq_raw)

    print(f"After cleaning: {len(iot_clean)} IoT rows, {len(openaq_clean)} OpenAQ rows.")

    clean_df = build_clean_table(iot_clean, openaq_clean)
    clean_df.to_csv("aqi_clean.csv", index=False)
    print(f"Saved {len(clean_df)} combined rows to aqi_clean.csv")

    load_to_snowflake(clean_df)  # no-op until Snowflake is configured

    return clean_df


if __name__ == "__main__":
    run_etl()