# DuckDB + MotherDuck Quickstart

This workspace has been configured with a Python virtual environment and the `duckdb` package installed.

## Prerequisites

To connect to MotherDuck, you need a MotherDuck account. You can authenticate either:
1. **Interactively (Browser SSO):** When you run the script, DuckDB will open a web browser tab for you to log in and authorize the connection.
2. **Via Token (Recommended):** You can set the `MOTHERDUCK_TOKEN` environment variable so that the script runs automatically without browser interaction.

### How to get your MotherDuck Token
1. Log in to your [MotherDuck Account](https://motherduck.com/).
2. Click on the user settings menu (top right) or navigate to your profile settings.
3. Find **Copy Token** and copy the token to your clipboard.

---

## Instructions

### 1. Open your terminal in this workspace directory
Make sure your terminal is navigated to the workspace directory:
```bash
cd /Users/vikassingh/Downloads/GIT/duckdb
```

### 2. Set your MotherDuck token (Optional but Recommended)
Run the following command in your terminal, replacing `your_token_here` with your actual MotherDuck token:
```bash
export MOTHERDUCK_TOKEN='your_token_here'
```

### 3. Run the demo script
Run the demo script using the Python interpreter inside the virtual environment:
```bash
.venv/bin/python motherduck_demo.py
```

This will run [motherduck_demo.py](file:///Users/vikassingh/Downloads/GIT/duckdb/motherduck_demo.py), connect to MotherDuck, and display your MotherDuck databases!
