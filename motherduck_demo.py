import os
import duckdb

def main():
    # MotherDuck uses a token for authentication.
    # The recommended way is to set the MOTHERDUCK_TOKEN environment variable.
    # You can find your token in the MotherDuck UI (Settings > Copy Token).
    token = os.environ.get("MOTHERDUCK_TOKEN")
    
    if not token:
        print("Note: MOTHERDUCK_TOKEN environment variable is not set.")
        print("DuckDB will prompt you to authenticate via your web browser when connecting.")
        print("To run non-interactively, set the environment variable:")
        print("export MOTHERDUCK_TOKEN='your_token_here'\n")

    print("Connecting to MotherDuck...")
    # 'md:' tells DuckDB to connect to MotherDuck.
    # If a token is set in the environment, it is automatically used.
    con = duckdb.connect('md:')
    
    print("\nSuccessfully connected!")
    print("Databases available in MotherDuck:")
    con.sql("SHOW DATABASES").show()

    # You can query a sample database/table if you have one.
    # For example:
    # con.sql("SELECT * FROM my_db.my_table LIMIT 5").show()

if __name__ == "__main__":
    main()
