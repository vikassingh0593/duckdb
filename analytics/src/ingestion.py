import polars as pl
import duckdb
import sys
import os

# Ensure our config directory is in path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../../src')))
try:
    import config
except ImportError:
    # fallback for standalone testing if needed
    print("Warning: config.py not found. Using local DuckDB.")
    def get_connection(): return duckdb.connect("local_analytics.db")
    class config: get_connection = get_connection

def ingest_data(con=None):
    if con is None:
        con = config.get_connection()
        
    print("Starting Ingestion...")
    seed_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '../seed'))
    
    df_customers = pl.read_csv(f"{seed_dir}/customers.csv")
    df_transactions = pl.read_csv(f"{seed_dir}/transactions.csv")
    
    con.sql("CREATE SCHEMA IF NOT EXISTS raw")
    
    # We must pass the variables locally so duckdb can see them via globals/locals,
    # or just use relation objects. DuckDB supports replacing directly from python variables
    # when they are in the local scope.
    con.sql("CREATE OR REPLACE TABLE raw.raw_customers AS SELECT * FROM df_customers")
    con.sql("CREATE OR REPLACE TABLE raw.raw_transactions AS SELECT * FROM df_transactions")
    
    print(f"Ingested {df_customers.height} customers and {df_transactions.height} transactions into raw schema.")
    return True

if __name__ == "__main__":
    ingest_data()
