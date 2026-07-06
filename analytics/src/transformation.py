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

def transform_duckdb(con, mode="motherduck"):
    """
    Performs transformations in DuckDB (local or MotherDuck).
    1. Imputes missing ages with the median age per country.
    2. Joins users with events, filters, and computes rolling transaction amount sum (window function).
    """
    print(f"\n--- Data Transformation Phase (DuckDB {mode.upper()}) ---")
    
    # Enable disk spilling for local execution to prevent OOM
    if mode == "local":
        con.sql("SET max_memory='4GB'")
        con.sql("SET temp_directory='analytics/data/duckdb_temp'")
        
    start_time = time.time()
    
    # 1. Clean Users: Impute missing age with country-level median
    print("Step 1: Imputing missing ages in users table...")
    clean_users_sql = """
    CREATE OR REPLACE TABLE staging.large_users_cleaned AS
    WITH country_medians AS (
        SELECT country, median(age) AS median_age
        FROM raw.large_users
        GROUP BY country
    )
    SELECT
        u.user_id,
        u.username,
        u.email,
        coalesce(u.age, m.median_age)::INT AS age,
        u.country,
        u.signup_date,
        u.is_active,
        u.subscription_tier,
        u.lifetime_value,
        u.last_login
    FROM raw.large_users u
    JOIN country_medians m ON u.country = m.country;
    """
    con.sql(clean_users_sql)
    
    # 2. Join, filter, and calculate rolling sum window function
    print("Step 2: Joining tables and calculating rolling sum over last 5 events per user...")
    clean_events_sql = """
    CREATE OR REPLACE TABLE staging.large_events_cleaned AS
    SELECT
        e.event_id,
        e.user_id,
        e.event_type,
        e.timestamp,
        e.amount,
        e.device,
        e.session_id,
        e.page_path,
        e.duration_ms,
        e.ip_address,
        u.country,
        u.subscription_tier,
        sum(coalesce(e.amount, 0.0)) OVER (
            PARTITION BY e.user_id 
            ORDER BY e.timestamp 
            ROWS BETWEEN 4 PRECEDING AND CURRENT ROW
        ) AS rolling_amount_last_5
    FROM raw.large_events e
    JOIN staging.large_users_cleaned u ON e.user_id = u.user_id
    WHERE e.timestamp <= '2026-07-06 23:59:59'::TIMESTAMP;
    """
    con.sql(clean_events_sql)
    
    duration = time.time() - start_time
    print(f"DuckDB Transformation finished in {duration:.2f} seconds.")
    
    # Verify staging table count
    con.sql("SELECT count(*) AS staging_events_count FROM staging.large_events_cleaned").show()
    
    return duration

def transform_polars():
    """
    Performs identical transformations in local Polars using LazyFrames and streaming mode.
    Reads from raw Parquet files and saves output to staging Parquet files.
    """
    print("\n--- Data Transformation Phase (Polars LAZY/STREAMING) ---")
    
    users_path = "analytics/data/large_users.parquet"
    events_path = "analytics/data/large_events.parquet"
    
    if not (os.path.exists(users_path) and os.path.exists(events_path)):
        print("Skipping Polars transformation: Local Parquet files not found (run ingestion in local mode first).")
        return None
        
    start_time = time.time()
    
    # 1. Scan Parquets lazily
    lf_users = pl.scan_parquet(users_path)
    lf_events = pl.scan_parquet(events_path)
    
    print("Step 1: Computing country-level median ages...")
    # Calculate country median age
    country_medians = (
        lf_users.group_by("country")
        .agg(pl.col("age").median().alias("median_age"))
    )
    
    # Clean users by joining with country medians and coalescing
    lf_users_cleaned = (
        lf_users.join(country_medians, on="country", how="left")
        .with_columns(
            pl.coalesce(pl.col("age"), pl.col("median_age")).cast(pl.Int32).alias("age")
        )
        .drop("median_age")
    )
    
    print("Step 2: Joining and computing rolling transaction sum per user...")
    # Join users and events
    lf_joined = lf_events.join(lf_users_cleaned, on="user_id", how="inner")
    
    # Filter out future events
    cutoff_time = pl.datetime(2026, 7, 6, 23, 59, 59)
    lf_filtered = lf_joined.filter(pl.col("timestamp") <= cutoff_time)
    
    # Sort and compute rolling sum partition-by user_id (min_periods=1 represents coalesced events)
    lf_transformed = (
        lf_filtered
        .sort(["user_id", "timestamp"])
        .with_columns(
            pl.col("amount").fill_null(0.0)
            .rolling_sum(window_size=5, min_periods=1)
            .over("user_id")
            .alias("rolling_amount_last_5")
        )
    )
    
    # Save transformed data to a staging Parquet file using Polars streaming
    staging_users_path = "analytics/data/large_users_cleaned.parquet"
    staging_events_path = "analytics/data/large_events_cleaned.parquet"
    
    print("Step 3: Streaming transformed output to staging Parquet files...")
    # Write users and events to staging
    lf_users_cleaned.sink_parquet(staging_users_path)
    lf_transformed.sink_parquet(staging_events_path)
    
    duration = time.time() - start_time
    print(f"Polars Transformation finished in {duration:.2f} seconds.")
    
    # Verify row count
    df_count = pl.scan_parquet(staging_events_path).select(pl.len()).collect()
    print(f"Polars Staging events count: {df_count.item():,}")
    
    return duration

if __name__ == "__main__":
    # Test using local DuckDB file if run directly
    con = duckdb.connect("analytics/data/large_perf.db")
    transform_duckdb(con, "local")
    transform_polars()
