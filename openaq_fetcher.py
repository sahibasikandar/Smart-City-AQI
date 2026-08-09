"""
Stage 1B - OpenAQ V3 API Fetcher
Smart City Air Quality Monitoring System

Fetches real AQI reference data for Pakistan from the OpenAQ V3 API:
1. Find Pakistan locations
2. Get sensors for each location
3. Get latest measurements
4. (optional) Get historical measurements

Saves raw JSON responses + a flattened CSV ready for the ETL stage.
"""

import csv
import json
import os
import time

import requests
from dotenv import load_dotenv

load_dotenv()  # reads .env file -> OPENAQ_API_KEY=your_key_here

BASE_URL = "https://api.openaq.org/v3"
API_KEY = os.environ.get("OPENAQ_API_KEY")

if not API_KEY:
    raise RuntimeError(
        "OPENAQ_API_KEY not found. Create a .env file with: OPENAQ_API_KEY=your_key_here"
    )

HEADERS = {"X-API-Key": API_KEY}
RATE_LIMIT_SLEEP = 1  # seconds between calls (60 req/min free tier)

OUTPUT_CSV = "openaq_readings.csv"
CSV_HEADERS = [
    "location_id", "station_name", "city", "country_code",
    "latitude", "longitude", "pollutant_type", "pollutant_value",
    "unit", "recorded_at",
]


def get_pakistan_locations(limit: int = 100) -> list:
    """Step 1 - Find Pakistan Locations"""
    url = f"{BASE_URL}/locations"
    params = {"iso": "PK", "limit": limit}
    resp = requests.get(url, headers=HEADERS, params=params, timeout=15)
    resp.raise_for_status()
    time.sleep(RATE_LIMIT_SLEEP)

    results = resp.json().get("results", [])
    locations = []
    for loc in results:
        locations.append({
            "location_id": loc.get("id"),
            "name": loc.get("name"),
            "city": loc.get("locality") or loc.get("name"),
            "latitude": loc.get("coordinates", {}).get("latitude"),
            "longitude": loc.get("coordinates", {}).get("longitude"),
            "country_code": loc.get("country", {}).get("code", "PK"),
        })
    print(f"Found {len(locations)} Pakistan locations.")
    return locations


def get_location_sensors(location_id: int) -> list:
    """Step 2 - Get Sensors for a Location"""
    url = f"{BASE_URL}/locations/{location_id}/sensors"
    resp = requests.get(url, headers=HEADERS, timeout=15)
    resp.raise_for_status()
    time.sleep(RATE_LIMIT_SLEEP)

    results = resp.json().get("results", [])
    sensors = []
    for s in results:
        sensors.append({
            "sensor_id": s.get("id"),
            "parameter_name": s.get("parameter", {}).get("name"),
            "parameter_units": s.get("parameter", {}).get("units"),
        })
    return sensors


def get_latest_measurements(location_id: int) -> list:
    """Step 3 - Get Latest Measurements for a location"""
    url = f"{BASE_URL}/locations/{location_id}/latest"
    resp = requests.get(url, headers=HEADERS, timeout=15)
    resp.raise_for_status()
    time.sleep(RATE_LIMIT_SLEEP)

    return resp.json().get("results", [])


def get_historical_measurements(sensor_id: int, date_from: str, date_to: str, limit: int = 100) -> list:
    """Step 4 (optional) - Get Historical Measurements for a sensor"""
    url = f"{BASE_URL}/sensors/{sensor_id}/measurements"
    params = {"date_from": date_from, "date_to": date_to, "limit": limit}
    resp = requests.get(url, headers=HEADERS, params=params, timeout=15)
    resp.raise_for_status()
    time.sleep(RATE_LIMIT_SLEEP)

    return resp.json().get("results", [])


def flatten_reading(location: dict, sensor: dict, latest_value: dict) -> dict:
    return {
        "location_id": location["location_id"],
        "station_name": location["name"],
        "city": location["city"],
        "country_code": location["country_code"],
        "latitude": location["latitude"],
        "longitude": location["longitude"],
        "pollutant_type": sensor["parameter_name"],
        "pollutant_value": latest_value.get("value"),
        "unit": sensor["parameter_units"],
        "recorded_at": latest_value.get("datetime", {}).get("utc"),
    }


def fetch_all() -> list:
    all_rows = []
    locations = get_pakistan_locations()

    # Save raw locations JSON for reference / debugging
    with open("openaq_locations_raw.json", "w") as f:
        json.dump(locations, f, indent=2)

    total = len(locations)
    for idx, location in enumerate(locations, start=1):
        loc_id = location["location_id"]
        print(f"[{idx}/{total}] Fetching location {loc_id} ({location['name']})...")
        try:
            sensors = get_location_sensors(loc_id)
            latest = get_latest_measurements(loc_id)
        except requests.RequestException as e:
            print(f"  Skipping location {loc_id} ({location['name']}): {e}")
            continue

        # latest results are keyed by sensorsId; match to sensor metadata
        sensor_by_id = {s["sensor_id"]: s for s in sensors}

        rows_this_location = 0
        for latest_value in latest:
            sensor_id = latest_value.get("sensorsId")
            sensor = sensor_by_id.get(sensor_id)
            if not sensor:
                continue
            row = flatten_reading(location, sensor, latest_value)
            all_rows.append(row)
            rows_this_location += 1

        print(f"  -> got {rows_this_location} readings (total so far: {len(all_rows)})")

        # Save progressively so an interrupted run still leaves usable data
        if idx % 10 == 0:
            save_to_csv(all_rows)

    return all_rows


def save_to_csv(rows: list):
    with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_HEADERS)
        writer.writeheader()
        writer.writerows(rows)
    print(f"Saved {len(rows)} OpenAQ readings to {OUTPUT_CSV}")


if __name__ == "__main__":
    rows = fetch_all()
    save_to_csv(rows)