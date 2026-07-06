import sys
import os
import time
import argparse
import duckdb
import polars as pl

# Ensure src directory is in path for imports
sys.path.append(os.path.abspath(os.path.dirname(__file__)))

from ingestion import generate_large_data
from transformation import transform_duckdb, transform_polars
from aggregation import aggregate_duckdb, aggregate_polars
import config

def print_results_table(results):
    """Prints a beautiful markdown table of the benchmarking results."""
    print("\n" + "="*60)
    print("           BENCHMARK PERFORMANCE SUMMARY")
    print("="*60)
    print(f"| Phase          | Engine              | Time (seconds) |")
    print(f"|----------------|---------------------|----------------|")
    
    for phase, engines in results.items():
        for engine, duration in engines.items():
            if duration is not None:
                print(f"| {phase:<14} | {engine:<19} | {duration:>14.2f} |")
            else:
                print(f"| {phase:<14} | {engine:<19} | { 'Skipped':>14} |")
    print("="*60)

def main():
    parser = argparse.ArgumentParser(description="DuckDB vs. Polars vs. MotherDuck Performance Benchmark")
    parser.add_argument("--scale", type=float, default=0.1, 
                        help="Scale factor for data generation (e.g. 1.0 = 5GB users + 10GB events, 0.1 = 500MB + 1GB)")
    parser.add_argument("--mode", type=str, default="motherduck", choices=["motherduck", "local", "both"],
                        help="Benchmark execution mode (motherduck, local, or both)")
    args = parser.parse_args()
    
    results = {
        "Ingestion": {},
        "Transformation": {},
        "Aggregation": {}
    }
    
    # Ensure directory exists for local outputs
    os.makedirs("analytics/data", exist_ok=True)
    
    # --- MOTHERDUCK RUN ---
    if args.mode in ["motherduck", "both"]:
        print("\n" + "="*60)
        print("                 MOTHERDUCK CLOUD RUN")
        print("="*60)
        
        try:
            con_md = config.get_connection()
            con_md.sql("CREATE DATABASE IF NOT EXISTS large_analytics_db")
            con_md.sql("USE large_analytics_db")
            
            # Ingestion
            ingest_times = generate_large_data(con=con_md, scale_factor=args.scale, mode="motherduck")
            results["Ingestion"]["MotherDuck Cloud"] = ingest_times["total_duration"]
            
            # Transformation
            trans_time = transform_duckdb(con=con_md, mode="motherduck")
            results["Transformation"]["MotherDuck Cloud"] = trans_time
            
            # Aggregation
            agg_time = aggregate_duckdb(con=con_md, mode="motherduck")
            results["Aggregation"]["MotherDuck Cloud"] = agg_time
            
        except Exception as e:
            print(f"\nError running MotherDuck benchmark: {e}")
            print("Make sure your MotherDuck token is set up correctly in environment variables or txt.txt.")
            results["Ingestion"]["MotherDuck Cloud"] = None
            results["Transformation"]["MotherDuck Cloud"] = None
            results["Aggregation"]["MotherDuck Cloud"] = None

    # --- LOCAL RUN ---
    if args.mode in ["local", "both"]:
        print("\n" + "="*60)
        print("                   LOCAL ENGINES RUN")
        print("="*60)
        
        # Connect to local DuckDB file
        db_path = "analytics/data/large_perf.db"
        con_local = duckdb.connect(db_path)
        
        # 1. Local DuckDB Benchmark
        print("\n--- Running Local DuckDB ---")
        con_local.sql("CREATE SCHEMA IF NOT EXISTS raw")
        con_local.sql("CREATE SCHEMA IF NOT EXISTS staging")
        con_local.sql("CREATE SCHEMA IF NOT EXISTS main")
        
        ingest_times_local = generate_large_data(con=con_local, scale_factor=args.scale, mode="local")
        results["Ingestion"]["Local DuckDB SQL"] = ingest_times_local["total_duration"]
        
        trans_time_local = transform_duckdb(con=con_local, mode="local")
        results["Transformation"]["Local DuckDB SQL"] = trans_time_local
        
        agg_time_local = aggregate_duckdb(con=con_local, mode="local")
        results["Aggregation"]["Local DuckDB SQL"] = agg_time_local
        
        # Close connection so Polars can safely read database if needed (optional)
        con_local.close()
        
        # 2. Local Polars Benchmark
        print("\n--- Running Local Polars ---")
        results["Ingestion"]["Local Polars (From CSV)"] = None  # We generate directly as Parquet for efficiency
        
        trans_time_pl = transform_polars()
        results["Transformation"]["Local Polars Lazy"] = trans_time_pl
        
        agg_time_pl = aggregate_polars()
        results["Aggregation"]["Local Polars Lazy"] = agg_time_pl

    # Print final execution time metrics
    print_results_table(results)

if __name__ == "__main__":
    main()
