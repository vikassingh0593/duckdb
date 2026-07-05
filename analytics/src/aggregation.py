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

def aggregate_data(con=None):
    if con is None:
        con = config.get_connection()
        
    print("Starting Aggregation...")
    
    con.sql("CREATE SCHEMA IF NOT EXISTS main")
    
    # Metric 1: Category Sales
    category_query = """
    SELECT 
        product_category,
        COUNT(transaction_id) as total_orders,
        SUM(amount) as total_revenue,
        AVG(amount) as avg_order_value
    FROM staging.cleaned_transactions
    GROUP BY product_category
    ORDER BY total_revenue DESC
    """
    
    con.sql(f"CREATE OR REPLACE TABLE main.category_sales_metrics AS {category_query}")
    print("Category Sales metrics created.")
    
    # Metric 2: Customer Segmentation
    segmentation_query = """
    WITH customer_spending AS (
        SELECT 
            customer_id,
            SUM(amount) as lifetime_value,
            COUNT(transaction_id) as purchase_frequency
        FROM staging.cleaned_transactions
        GROUP BY customer_id
    )
    SELECT 
        c.region,
        CASE 
            WHEN c.age < 30 THEN 'Under 30'
            WHEN c.age BETWEEN 30 AND 50 THEN '30 - 50'
            ELSE 'Over 50'
        END as age_group,
        COUNT(c.customer_id) as customer_count,
        SUM(COALESCE(s.lifetime_value, 0)) as segment_revenue,
        AVG(COALESCE(s.lifetime_value, 0)) as avg_customer_value
    FROM staging.cleaned_customers c
    LEFT JOIN customer_spending s ON c.customer_id = s.customer_id
    GROUP BY c.region, age_group
    ORDER BY segment_revenue DESC
    """
    
    con.sql(f"CREATE OR REPLACE TABLE main.customer_segmentation_metrics AS {segmentation_query}")
    print("Customer Segmentation metrics created.")
    
    return True

if __name__ == "__main__":
    aggregate_data()
