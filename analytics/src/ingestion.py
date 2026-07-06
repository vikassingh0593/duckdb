import sys
import os
import time
import duckdb
import polars as pl

# Ensure src directory is in path for config
sys.path.append(os.path.abspath(os.path.dirname(__file__)))
try:
    import config
except ImportError:
    class config:
        @staticmethod
        def get_connection():
            return duckdb.connect("analytics/data/large_perf.db")

def generate_large_data(con=None, scale_factor=1.0, mode="motherduck"):
    """
    Generates synthetic datasets for large scale testing.
    At scale_factor = 1.0:
      - raw.large_users: 50 million rows (~5 GB)
      - raw.large_events: 100 million rows (~10 GB)
    """
    if con is None:
        con = config.get_connection()
        
    num_users = int(50_000_000 * scale_factor)
    num_events = int(100_000_000 * scale_factor)
    
    print(f"\n--- Data Ingestion Phase ({mode.upper()}) ---")
    print(f"Scale Factor: {scale_factor}")
    print(f"Targeting: {num_users:,} users, {num_events:,} events...")
    
    # 1. Initialize schemas
    con.sql("CREATE SCHEMA IF NOT EXISTS raw")
    con.sql("CREATE SCHEMA IF NOT EXISTS staging")
    con.sql("CREATE SCHEMA IF NOT EXISTS main")
    
    # Enable disk spilling for local execution to prevent OOM
    if mode == "local":
        con.sql("SET max_memory='4GB'")
        con.sql("SET temp_directory='analytics/data/duckdb_temp'")
        os.makedirs("analytics/data/duckdb_temp", exist_ok=True)

    start_time = time.time()
    
    # 2. Generate large_users table (Exactly 10 columns)
    print("Generating raw.large_users table...")
    users_sql = f"""
    CREATE OR REPLACE TABLE raw.large_users AS
    SELECT
        id AS user_id,
        'user_' || id::VARCHAR AS username,
        'user_' || id::VARCHAR || '@example.com' AS email,
        -- ~5% nulls in age column to test null imputation
        CASE WHEN (random() < 0.05) THEN NULL ELSE (18 + (random() * 70))::INT END AS age,
        -- Random country from 10 distinct values
        (ARRAY['US', 'CA', 'GB', 'FR', 'DE', 'IN', 'JP', 'BR', 'AU', 'ZA'])[floor(random() * 10)::INT + 1] AS country,
        -- Signup date between 2020-01-01 and 2026-01-01
        '2020-01-01'::DATE + (random() * 2191)::INT AS signup_date,
        (random() < 0.85)::BOOLEAN AS is_active,
        -- Random subscription tier
        (ARRAY['free', 'basic', 'premium', 'enterprise'])[floor(random() * 4)::INT + 1] AS subscription_tier,
        (random() * 10000.0)::DOUBLE AS lifetime_value,
        '2020-01-01 00:00:00'::TIMESTAMP + (random() * 189302400)::INTERVAL AS last_login
    FROM range(1, {num_users} + 1) t(id);
    """
    con.sql(users_sql)
    users_duration = time.time() - start_time
    print(f"Generated large_users in {users_duration:.2f} seconds.")
    
    # 3. Generate large_events table (Exactly 10 columns)
    print("Generating raw.large_events table...")
    events_start = time.time()
    events_sql = f"""
    CREATE OR REPLACE TABLE raw.large_events AS
    SELECT
        id AS event_id,
        floor(random() * {num_users})::BIGINT + 1 AS user_id,
        (ARRAY['click', 'view', 'purchase', 'login', 'logout'])[floor(random() * 5)::INT + 1] AS event_type,
        '2020-01-01 00:00:00'::TIMESTAMP + (random() * 189302400)::INTERVAL AS timestamp,
        -- Amount only populated for purchase events
        CASE WHEN event_type = 'purchase' THEN (random() * 500.0)::DOUBLE ELSE NULL END AS amount,
        (ARRAY['desktop', 'mobile', 'tablet', 'smart_tv'])[floor(random() * 4)::INT + 1] AS device,
        md5(random()::VARCHAR) AS session_id,
        (ARRAY['/home', '/search', '/product', '/cart', '/checkout'])[floor(random() * 5)::INT + 1] AS page_path,
        (random() * 120000)::INT AS duration_ms,
        (floor(random() * 223)::INT + 1)::VARCHAR || '.' || floor(random() * 255)::INT::VARCHAR || '.' || floor(random() * 255)::INT::VARCHAR || '.' || floor(random() * 255)::INT::VARCHAR AS ip_address
    FROM range(1, {num_events} + 1) t(id);
    """
    con.sql(events_sql)
    events_duration = time.time() - events_start
    total_duration = time.time() - start_time
    print(f"Generated large_events in {events_duration:.2f} seconds.")
    print(f"Total Ingestion/Generation time: {total_duration:.2f} seconds.")
    
    # Verify schemas and row counts
    print("\nVerification:")
    con.sql("SHOW TABLES FROM raw").show()
    con.sql("SELECT count(*) AS users_count FROM raw.large_users").show()
    con.sql("SELECT count(*) AS events_count FROM raw.large_events").show()
    
    # For Local mode, export to Parquet files so Polars can perform lazy local benchmarks
    if mode == "local":
        print("\nExporting tables to Parquet for local Polars benchmarking...")
        export_start = time.time()
        os.makedirs("analytics/data", exist_ok=True)
        con.sql("COPY raw.large_users TO 'analytics/data/large_users.parquet' (FORMAT PARQUET)")
        con.sql("COPY raw.large_events TO 'analytics/data/large_events.parquet' (FORMAT PARQUET)")
        print(f"Exported Parquet files in {time.time() - export_start:.2f} seconds.")
        
    return {
        "users_duration": users_duration,
        "events_duration": events_duration,
        "total_duration": total_duration
    }

if __name__ == "__main__":
    # Default to a safe dry-run scale of 0.05 (2.5M users, 5M events) when run directly
    scale = 0.05
    if len(sys.argv) > 1:
        scale = float(sys.argv[1])
        
    mode = "motherduck"
    if len(sys.argv) > 2:
        mode = sys.argv[2]
        
    if mode == "motherduck":
        con = config.get_connection()
    else:
        con = duckdb.connect("analytics/data/large_perf.db")
        
    generate_large_data(con, scale, mode)
