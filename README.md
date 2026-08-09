# Smart City Air Quality Monitoring System

An end-to-end pipeline that simulates IoT air-quality sensors, pulls real
readings from the OpenAQ API, cleans and loads everything into Snowflake,
and visualizes it on a live Streamlit dashboard.

**Pipeline:** IoT Simulator + OpenAQ Fetcher → CSV/Snowflake (RAW) → ETL → Snowflake (CLEAN / ANALYTICS) → Streamlit Dashboard

---

## 1. Prerequisites

- Python 3.10+
- A Snowflake account with a user that can create databases/warehouses
- A free OpenAQ API key: https://explore.openaq.org/register

---

## 2. Project structure

```
Airquality/
├── config/                  # Airflow/project config (if used)
├── screenshots/             # screenshots + demo video for submission
├── iot_simulator.py         # generates fake sensor readings -> Snowflake
├── openaq_fetcher.py        # pulls real readings from OpenAQ -> openaq_readings.csv
├── openaq_loader.py         # loads openaq_readings.csv -> Snowflake RAW.OPENAQ_RAW
├── etl_pipeline.py          # RAW -> CLEAN -> ANALYTICS
├── dashboard.py             # Streamlit dashboard
├── snowflake_schema.sql     # all databases/schemas/tables
├── test_connection.py       # quick Snowflake connectivity check
├── requirements.txt
├── .env                     # your own credentials (never committed)
└── README.md
```

---

## 3. Setup steps

### Step 1 — Clone and create a virtual environment

```bash
git clone https://github.com/sahibasikandar/Smart-City-AQI.git
cd Smart-City-AQI
python -m venv myenv
myenv\Scripts\activate        # Windows
pip install -r requirements.txt
```

### Step 2 — Configure Snowflake credentials

Create a `.env` file in the project root:

```
SNOWFLAKE_USER=your_username
SNOWFLAKE_PASSWORD=your_password
SNOWFLAKE_ACCOUNT=your_account_identifier      # e.g. abcd-xy12345
SNOWFLAKE_WAREHOUSE=COMPUTE_WH
OPENAQ_API_KEY=your_openaq_api_key
```

`.env` is listed in `.gitignore` and is never committed.

### Step 3 — Create the Snowflake schema

Run `snowflake_schema.sql` once in a Snowsight worksheet (or via SnowSQL).
This creates the `SMART_CITY_AQI` database with `RAW`, `CLEAN`, and
`ANALYTICS` schemas (Bronze / Silver / Gold layers).

### Step 4 — Verify your connection (optional)

```bash
python test_connection.py
```

---

## 4. Running each script

Run these in this order:

**1. Start the IoT sensor simulator** (streams fake readings into `RAW.IOT_READINGS`):
```bash
python iot_simulator.py
```

**2. Fetch real OpenAQ data** (saves to `openaq_readings.csv`):
```bash
python openaq_fetcher.py
```

**3. Load the OpenAQ CSV into Snowflake** (`RAW.OPENAQ_RAW`):
```bash
python openaq_loader.py
```

**4. Run the ETL pipeline** (RAW → CLEAN.AQI_CLEAN → ANALYTICS.CITY_DAILY):
```bash
python etl_pipeline.py
```

**5. Launch the dashboard:**
```bash
streamlit run dashboard.py
```
Open the URL Streamlit prints (usually `http://localhost:8501`).

---

## 5. Verifying data is flowing

In Snowsight, run:
```sql
SELECT COUNT(*) FROM SMART_CITY_AQI.RAW.IOT_READINGS;
SELECT COUNT(*) FROM SMART_CITY_AQI.RAW.OPENAQ_RAW;
SELECT * FROM SMART_CITY_AQI.CLEAN.AQI_CLEAN ORDER BY recorded_at DESC LIMIT 20;
SELECT * FROM SMART_CITY_AQI.ANALYTICS.CITY_DAILY ORDER BY report_date DESC;
```

---

## 6. Screenshots & demo

See the `screenshots/` folder for:
- `iot_simulator.jpeg`, `openaq_fetcher.jpeg`, `etl_pipeline.jpeg` — script runs
- `snowflake_bronze.jpeg`, `snowflake_silver_gold.jpeg` — Snowflake data checks
- `dashboard1.jpeg`, `dashboard2.jpeg`, `dashboard3.jpeg` — dashboard views
- `Smart_Air_Quality_Project.mkv` — 5-minute demo recording

---

## 7. Tech stack

- **Simulation:** Python (random/Gaussian sensor readings)
- **Real data:** OpenAQ v3 API
- **Warehouse:** Snowflake
- **Dashboard:** Streamlit + Plotly
