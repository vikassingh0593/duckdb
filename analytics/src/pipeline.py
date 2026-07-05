import sys
import os
import duckdb

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../../src')))
try:
    import config
except ImportError:
    def get_connection(): return duckdb.connect("local_analytics.db")
    class config: get_connection = get_connection

from ingestion import ingest_data
from transformation import transform_data
from aggregation import aggregate_data

def run_pipeline():
    print("=== Starting Analytics Pipeline ===")
    con = config.get_connection()
    
    con.sql("CREATE DATABASE IF NOT EXISTS analytics_db")
    con.sql("USE analytics_db")
    
    ingest_data(con)
    transform_data(con)
    aggregate_data(con)
    
    print("=== Pipeline Complete ===")
    
    print("\nMain Schema Tables:")
    con.sql("SHOW TABLES FROM main").show()
    
if __name__ == "__main__":
    run_pipeline()
