# DuckDB + Polars MotherDuck Analytics Pipeline (Notebook)

This folder contains a complete interactive pipeline demonstrating how to setup a MotherDuck database, schema, generate mock transactional data, clean it, run aggregations, and save results back to MotherDuck.

## Folder Structure

```text
analytics/
├── data/                       # Local raw & processed data cache (gitignored)
├── src/
│   ├── __init__.py
│   └── config.py               # Token loading configuration (reads from environment or ../txt.txt)
├── analytics_pipeline.ipynb    # Main pipeline notebook containing all code & explanations
└── README.md                   # This file
```

---

## Getting Started

### 1. Prerequisites
Ensure that the virtual environment is set up and activated:
```bash
source .venv/bin/activate
```
Make sure your MotherDuck token is available either in the `MOTHERDUCK_TOKEN` environment variable or in `txt.txt` in the root of the project.

### 2. Install Kernel dependencies
To run a Jupyter Notebook inside your virtual environment using VS Code, you need `ipykernel` installed in your `.venv`. Let's install it if you haven't:
```bash
.venv/bin/pip install ipykernel
```

### 3. Open the Notebook
1. Open the [analytics_pipeline.ipynb](file:///Users/vikassingh/Downloads/GIT/duckdb/analytics/analytics_pipeline.ipynb) file in VS Code.
2. In the top-right corner of the notebook editor, click **Select Kernel**.
3. Choose **Python Environments** -> select the `.venv` virtual environment interpreter (Python 3.12.x).
4. Run the cells in order!

---

## Database Schema Structure

After running the notebook, you will find the following structure in your MotherDuck account:

- **Database**: `analytics_db`
  - **Schema**: `raw`
    - `raw_customers`: Raw customer dataset (including raw `age` column with null values).
    - `raw_transactions`: Raw transaction dataset.
  - **Schema**: `staging`
    - `cleaned_customers`: Cleaned customer dataset with imputed age values.
  - **Schema**: `main`
    - `category_sales_metrics`: Total revenue, order count, and average order value per product category.
    - `customer_segmentation_metrics`: Segment metrics representing customer counts and average lifetime values by region and age range.
