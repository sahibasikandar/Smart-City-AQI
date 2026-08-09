# Smart City Air Quality Monitoring System

An end-to-end pipeline that simulates IoT air-quality sensors, pulls real
readings from the OpenAQ API, cleans and loads everything into Snowflake,
and visualizes it on a live Streamlit dashboard.

**Pipeline:** Sensor Simulator + OpenAQ Fetcher → Snowflake (RAW) → ETL → Snowflake (CLEAN / ANALYTICS) → Streamlit Dashboard

---

## 1. Prerequisites

- Python 3.10+
- A Snowflake account (trial account is fine) with a user that can create databases/warehouses
- A free OpenAQ API key: https://explore.openaq.org/register

---

## 2. Project structure

```
smart-city-aqi/
├── simulator/
│   └── sensor_simulator.py     # generates fake sensor readings
├── openaq_fetcher/
│   └── fetch_openaq.py         # pulls real readings from OpenAQ
├── etl/
│   └── etl_pipeline.py         # RAW -> CLEAN -> ANALYTICS
├── sql/
│   └── snowflake_schema.sql    # all databases/schemas/tables
├── dashboard/
│   └── dashboard.py            # Streamlit dashboard
├── requirements.txt
├── .env.example
└── README.md
```

---

## 3. Setup steps

### Step 1 — Clone and create a virtual environment

```bash
git clone <your-repo-url>
cd smart-city-aqi
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### Step 2 — Configure Snowflake credentials

Copy the example env file and fill in your own values:

```bash
cp .env.example .env
```

`.env`:
```
SNOWFLAKE_USER=your_username
SNOWFLAKE_PASSWORD=your_password
SNOWFLAKE_ACCOUNT=your_account_identifier      # e.g. abcd-xy12345
SNOWFLAKE_WAREHOUSE=AQI_WH
OPENAQ_API_KEY=your_openaq_api_key
```

`.env` is never committed — it's already listed in `.gitignore`.

### Step 3 — Create the Snowflake schema

Run `sql/snowflake_schema.sql` once, either by pasting it into a Snowsight
worksheet, or via SnowSQL:

```bash
snowsql -a <account> -u <user> -f sql/snowflake_schema.sql
```

This creates the `AQI_WH` warehouse and the `SMART_CITY_AQI` database with
`RAW`, `CLEAN`, and `ANALYTICS` schemas.

---

## 4. Running each script

Run these in **separate terminals**, in this order:

**1. Start the sensor simulator** (keeps running, streams fake readings every 10s):
```bash
python simulator/sensor_simulator.py
```

**2. Fetch real OpenAQ data** (run once, or add `--loop` to keep polling every 5 min):
```bash
python openaq_fetcher/fetch_openaq.py
python openaq_fetcher/fetch_openaq.py --loop
```

**3. Run the ETL pipeline** (moves RAW → CLEAN → ANALYTICS; run repeatedly or on a schedule):
```bash
python etl/etl_pipeline.py
```

**4. Launch the dashboard:**
```bash
streamlit run dashboard/dashboard.py
```
Open the URL Streamlit prints (usually `http://localhost:8501`).

---

## 5. Verifying data is flowing

In Snowsight, run:
```sql
SELECT COUNT(*) FROM SMART_CITY_AQI.RAW.SENSOR_READINGS_RAW;
SELECT COUNT(*) FROM SMART_CITY_AQI.RAW.OPENAQ_RAW;
SELECT * FROM SMART_CITY_AQI.CLEAN.AQI_CLEAN ORDER BY RECORDED_AT DESC LIMIT 20;
SELECT * FROM SMART_CITY_AQI.ANALYTICS.CITY_DAILY ORDER BY REPORT_DATE DESC;
```

---

## 6. Tech stack

- **Simulation:** Python (random/Gaussian sensor readings)
- **Real data:** OpenAQ v3 API
- **Warehouse:** Snowflake
- **Dashboard:** Streamlit + Plotly
