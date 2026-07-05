import os
import duckdb
import polars as pl

def get_token_from_txt():
    # Attempt to read the token from txt.txt
    if os.path.exists("txt.txt"):
        try:
            with open("txt.txt", "r") as f:
                content = f.read().strip()
                if "motherduck token - " in content:
                    return content.split("motherduck token - ")[1].strip()
                elif content:
                    # Fallback in case the file contains just the token
                    return content
        except Exception as e:
            print(f"Warning: Could not read token from txt.txt: {e}")
    return None

def main():
    # 1. Retrieve the MotherDuck token (Check env first, then txt.txt)
    token = os.environ.get("MOTHERDUCK_TOKEN")
    if not token:
        token = get_token_from_txt()
    
    # 2. Establish connection to MotherDuck
    if token:
        print("Connecting to MotherDuck using token...")
        con = duckdb.connect(f'md:?token={token}')
    else:
        print("Note: No MotherDuck token found in MOTHERDUCK_TOKEN environment variable or txt.txt.")
        print("DuckDB will prompt you to authenticate via your web browser when connecting.\n")
        print("Connecting to MotherDuck...")
        con = duckdb.connect('md:')
    
    print("\nSuccessfully connected!")
    print("Databases available in MotherDuck:")
    con.sql("SHOW DATABASES").show()

    # --- Part 1: Convert a DuckDB query to a Polars DataFrame ---
    print("\n--- Part 1: DuckDB to Polars ---")
    print("Querying system tables and converting the result to a Polars DataFrame...")
    
    # Query information_schema to list schemas and convert to Polars using .pl()
    df_schemas = con.sql("SELECT catalog_name, schema_name FROM information_schema.schemata LIMIT 5").pl()
    
    print("\nPolars DataFrame created successfully:")
    print(df_schemas)
    print("Type of DataFrame:", type(df_schemas))

    # --- Part 2: Query a Polars DataFrame using DuckDB SQL ---
    print("\n--- Part 2: Polars to DuckDB ---")
    print("Creating a local Polars DataFrame...")
    local_df = pl.DataFrame({
        "employee_id": [101, 102, 103],
        "name": ["Alice", "Bob", "Charlie"],
        "salary": [75000, 82000, 95000]
    })
    print(local_df)

    print("\nQuerying the Polars DataFrame using DuckDB SQL...")
    # DuckDB can query the local_df variable directly from the local scope!
    res = con.sql("SELECT name, salary * 1.1 AS new_salary FROM local_df WHERE salary > 80000").pl()
    print("\nResulting Polars DataFrame after DuckDB transformation:")
    print(res)

if __name__ == "__main__":
    main()


