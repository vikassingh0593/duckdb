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

def aggregate_duckdb(con, mode="motherduck"):
    """
    Performs aggregations in DuckDB (local or MotherDuck).
    1. Metric 1: Group by country and subscription tier to calculate revenue, purchase counts, active users, etc.
    2. Metric 2: Rank page paths per country by popularity and extract the top 3.
    """
    print(f"\n--- Data Aggregation Phase (DuckDB {mode.upper()}) ---")
    
    if mode == "local":
        con.sql("SET max_memory='4GB'")
        con.sql("SET temp_directory='analytics/data/duckdb_temp'")
        
    start_time = time.time()
    
    # 1. Tier Metrics
    print("Step 1: Calculating country and subscription tier metrics...")
    tier_sql = """
    CREATE OR REPLACE TABLE main.large_tier_metrics AS
    SELECT
        country,
        subscription_tier,
        count(DISTINCT user_id) AS active_users,
        count(event_id) AS total_events,
        count(amount) AS total_purchases,
        sum(coalesce(amount, 0.0)) AS total_revenue,
        avg(amount) AS avg_purchase_amount
    FROM staging.large_events_cleaned
    GROUP BY country, subscription_tier
    ORDER BY total_revenue DESC;
    """
    con.sql(tier_sql)
    
    # 2. Page Popularity
    print("Step 2: Calculating top 3 page paths per country by pageviews...")
    popularity_sql = """
    CREATE OR REPLACE TABLE main.large_page_popularity AS
    WITH ranked_pages AS (
        SELECT
            country,
            page_path,
            count(*) AS pageviews,
            row_number() OVER (PARTITION BY country ORDER BY count(*) DESC) AS popularity_rank
        FROM staging.large_events_cleaned
        GROUP BY country, page_path
    )
    SELECT country, page_path, pageviews, popularity_rank
    FROM ranked_pages
    WHERE popularity_rank <= 3
    ORDER BY country, popularity_rank;
    """
    con.sql(popularity_sql)
    
    duration = time.time() - start_time
    print(f"DuckDB Aggregation finished in {duration:.2f} seconds.")
    
    print("\nSample Tier Metrics:")
    con.sql("SELECT * FROM main.large_tier_metrics LIMIT 5").show()
    print("Sample Page Popularity:")
    con.sql("SELECT * FROM main.large_page_popularity LIMIT 6").show()
    
    return duration

def aggregate_polars():
    """
    Performs identical aggregations in local Polars using LazyFrames and streaming mode.
    Reads from staging Parquet files and saves output to main Parquet files.
    """
    print("\n--- Data Aggregation Phase (Polars LAZY/STREAMING) ---")
    
    events_path = "analytics/data/large_events_cleaned.parquet"
    
    if not os.path.exists(events_path):
        print("Skipping Polars aggregation: Local staging Parquet file not found.")
        return None
        
    start_time = time.time()
    
    # Scan Parquet
    lf_events = pl.scan_parquet(events_path)
    
    print("Step 1: Calculating country and subscription tier metrics...")
    lf_tier_metrics = (
        lf_events.group_by(["country", "subscription_tier"])
        .agg([
            pl.col("user_id").n_unique().alias("active_users"),
            pl.col("event_id").count().alias("total_events"),
            pl.col("amount").count().alias("total_purchases"),
            pl.col("amount").fill_null(0.0).sum().alias("total_revenue"),
            pl.col("amount").mean().alias("avg_purchase_amount")
        ])
        .sort("total_revenue", descending=True)
    )
    
    print("Step 2: Calculating top 3 page paths per country...")
    lf_page_popularity = (
        lf_events.group_by(["country", "page_path"])
        .agg(pl.len().alias("pageviews"))
        .with_columns(
            pl.col("pageviews").rank(method="ordinal", descending=True)
            .over("country")
            .alias("popularity_rank")
        )
        .filter(pl.col("popularity_rank") <= 3)
        .sort(["country", "popularity_rank"])
    )
    
    # Save outputs to Parquet files
    main_tier_path = "analytics/data/large_tier_metrics.parquet"
    main_popularity_path = "analytics/data/large_page_popularity.parquet"
    
    print("Step 3: Streaming aggregated outputs to main Parquet files...")
    lf_tier_metrics.sink_parquet(main_tier_path)
    lf_page_popularity.sink_parquet(main_popularity_path)
    
    duration = time.time() - start_time
    print(f"Polars Aggregation finished in {duration:.2f} seconds.")
    
    # Show sample output
    print("\nSample Polars Tier Metrics:")
    df_sample = pl.read_parquet(main_tier_path).head(5)
    print(df_sample)
    
    return duration

if __name__ == "__main__":
    # Test using local DuckDB file if run directly
    con = duckdb.connect("analytics/data/large_perf.db")
    aggregate_duckdb(con, "local")
    aggregate_polars()
