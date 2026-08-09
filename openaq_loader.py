"""
Stage 1B (part 2) - OpenAQ CSV -> Snowflake Loader
Smart City Air Quality Monitoring System

Reads the CSV produced by openaq_fetcher.py (openaq_readings.csv) and
loads every row into Snowflake RAW.OPENAQ_RAW.

Run this AFTER openaq_fetcher.py has produced openaq_readings.csv:

    python openaq_loader.py

Safe to re-run: every run is a fresh append. If you don't want duplicates
across runs, truncate RAW.OPENAQ_RAW first (see note at the bottom).
"""

import os

import pandas as pd
import snowflake.connector
from dotenv import load_dotenv

load_dotenv()

CSV_PATH = "openaq_readings.csv"

# Must match RAW.OPENAQ_RAW column order (excluding auto columns raw_id, ingested_at)
INSERT_COLUMNS = [
    "location_id", "station_name", "city", "country_code",
    "latitude", "longitude", "pollutant_type", "pollutant_value",
    "unit", "recorded_at",
]


def get_connection():
    return snowflake.connector.connect(
        user=os.environ["SNOWFLAKE_USER"],
        password=os.environ["SNOWFLAKE_PASSWORD"],
        account=os.environ["SNOWFLAKE_ACCOUNT"],
        warehouse=os.environ["SNOWFLAKE_WAREHOUSE"],
        database="SMART_CITY_AQI",
        schema="RAW",
    )


def load_csv():
    if not os.path.exists(CSV_PATH):
        raise FileNotFoundError(
            f"{CSV_PATH} not found. Run openaq_fetcher.py first to generate it."
        )

    df = pd.read_csv(CSV_PATH)
    df = df[INSERT_COLUMNS]          # keep only the columns we need, in order

    records = df.to_dict(orient="records")

    # Convert NaN -> None row by row. Doing this on the DataFrame itself
    # doesn't work reliably: float columns silently turn None back into
    # NaN because the column dtype stays float64. Plain dicts don't have
    # that restriction, so we fix it up after to_dict().
    for row in records:
        for key, val in row.items():
            if pd.isna(val):
                row[key] = None

    return records


def insert_rows(conn, rows):
    if not rows:
        print("No rows to insert.")
        return 0

    placeholders = ", ".join(f"%({col})s" for col in INSERT_COLUMNS)
    columns_sql = ", ".join(INSERT_COLUMNS)

    cur = conn.cursor()
    try:
        cur.executemany(
            f"INSERT INTO RAW.OPENAQ_RAW ({columns_sql}) VALUES ({placeholders})",
            rows,
        )
        conn.commit()
    finally:
        cur.close()

    return len(rows)


def main():
    print(f"Reading {CSV_PATH}...")
    rows = load_csv()
    print(f"Loaded {len(rows)} rows from CSV.")

    print("Connecting to Snowflake...")
    conn = get_connection()
    try:
        inserted = insert_rows(conn, rows)
        print(f"Inserted {inserted} rows into RAW.OPENAQ_RAW.")
    finally:
        conn.close()


if __name__ == "__main__":
    main()

# -------------------------------------------------------------------
# Note: to avoid duplicate rows if you fetch + load multiple times,
# run this once in Snowflake before re-loading:
#   TRUNCATE TABLE RAW.OPENAQ_RAW;
# -------------------------------------------------------------------