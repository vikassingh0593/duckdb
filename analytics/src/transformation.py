import polars as pl
import duckdb
import sys
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../../src')))
try:
    import config
except ImportError:
    def get_connection(): return duckdb.connect("local_analytics.db")
    class config: get_connection = get_connection

def transform_data(con=None):
    if con is None:
        con = config.get_connection()
        
    print("Starting Transformation...")
    
    con.sql("CREATE SCHEMA IF NOT EXISTS staging")
    
    # 1. Clean Customers
    df_raw_cust = con.sql("SELECT * FROM raw.raw_customers").pl()
    
    # Impute missing ages with median by region
    # To handle string "null" from csv, first cast to Int64 if possible
    # CSV might have read empty string as null or literal string
    # Let's ensure age is parsed as integer where possible
    df_raw_cust = df_raw_cust.with_columns(
        pl.col("age").cast(pl.Int64, strict=False)
    )
    
    median_ages = df_raw_cust.group_by("region").agg(pl.col("age").median().alias("median_age"))
    
    df_cleaned_cust = df_raw_cust.join(median_ages, on="region").with_columns(
        pl.coalesce(pl.col("age"), pl.col("median_age")).cast(pl.Int64).alias("age")
    ).drop("median_age")
    
    con.sql("CREATE OR REPLACE TABLE staging.cleaned_customers AS SELECT * FROM df_cleaned_cust")
    print(f"Cleaned customers saved to staging. Total nulls in age: {df_cleaned_cust['age'].null_count()}")
    
    # 2. Transactions (just copy to staging for now, can add cleaning here later)
    con.sql("CREATE OR REPLACE TABLE staging.cleaned_transactions AS SELECT * FROM raw.raw_transactions")
    print("Transactions copied to staging.")
    
    return True

if __name__ == "__main__":
    transform_data()
