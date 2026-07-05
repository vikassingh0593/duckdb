import os
import random
import csv
from datetime import datetime, timedelta

def generate_data():
    seed_dir = "analytics/seed"
    os.makedirs(seed_dir, exist_ok=True)
    
    random.seed(42)

    # 1. Generate Customers Data
    num_customers = 100
    regions = ["North America", "Europe", "Asia-Pacific", "Latin America"]

    customers = []
    for i in range(1, num_customers + 1):
        age = random.randint(18, 70)
        # 10% nulls
        if i % 10 == 0:
            age = ""
        customers.append({
            "customer_id": f"CUST_{i:03d}",
            "name": f"Customer_{i}",
            "age": age,
            "region": random.choice(regions),
            "signup_date": (datetime(2025, 1, 1) + timedelta(days=random.randint(0, 365))).strftime("%Y-%m-%d")
        })

    with open(f"{seed_dir}/customers.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["customer_id", "name", "age", "region", "signup_date"])
        writer.writeheader()
        writer.writerows(customers)
    print(f"Generated {len(customers)} customers in {seed_dir}/customers.csv")

    # 2. Generate Transactions Data
    num_transactions = 500
    categories = ["Electronics", "Apparel", "Home & Kitchen", "Books", "Beauty"]
    payments = ["Credit Card", "PayPal", "Bank Transfer", "Crypto"]

    transactions = []
    for i in range(1, num_transactions + 1):
        transactions.append({
            "transaction_id": f"TXN_{i:05d}",
            "customer_id": f"CUST_{random.randint(1, num_customers):03d}",
            "purchase_date": (datetime(2026, 1, 1) + timedelta(days=random.randint(0, 180))).strftime("%Y-%m-%d %H:%M:%S"),
            "product_category": random.choice(categories),
            "amount": round(random.uniform(5.0, 1200.0), 2),
            "payment_method": random.choice(payments)
        })

    with open(f"{seed_dir}/transactions.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["transaction_id", "customer_id", "purchase_date", "product_category", "amount", "payment_method"])
        writer.writeheader()
        writer.writerows(transactions)
    print(f"Generated {len(transactions)} transactions in {seed_dir}/transactions.csv")

if __name__ == "__main__":
    generate_data()
