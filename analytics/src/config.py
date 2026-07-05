import os
import duckdb

def get_token():
    # 1. Check environment variable first
    token = os.environ.get("MOTHERDUCK_TOKEN")
    if token:
        return token
        
    # 2. Check for txt.txt in standard workspace locations
    # (Checking relative to current working directory and file path)
    search_paths = [
        "txt.txt",
        "../txt.txt",
        "../../txt.txt"
    ]
    
    try:
        current_dir = os.path.dirname(os.path.abspath(__file__))
        search_paths.append(os.path.join(current_dir, "txt.txt"))
        search_paths.append(os.path.join(current_dir, "../txt.txt"))
        search_paths.append(os.path.join(current_dir, "../../txt.txt"))
    except NameError:
        pass

    for path in search_paths:
        if os.path.exists(path):
            try:
                with open(path, "r") as f:
                    content = f.read().strip()
                    if "motherduck token - " in content:
                        return content.split("motherduck token - ")[1].strip()
                    elif content and len(content) > 20:  # Simple check for a raw token string
                        return content
            except Exception as e:
                print(f"Warning: Failed to read token from {path}: {e}")
                
    return None

def get_connection():
    """
    Establishes and returns a connection to MotherDuck.
    Checks for a cached or configured token to avoid browser prompt.
    """
    token = get_token()
    if token:
        print("Connecting to MotherDuck using token...")
        return duckdb.connect(f"md:?token={token}")
    else:
        print("Note: MotherDuck token not found. Connecting via Browser SSO...")
        return duckdb.connect("md:")
