import os
import csv
from typing import List, Dict, Any

# Resolve absolute path to the data folder
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
DATA_DIR = os.path.join(BASE_DIR, "data")

def get_csv_path(filename: str) -> str:
    """Returns absolute path of CSV file within data directory, creating folder if needed."""
    if not os.path.exists(DATA_DIR):
        os.makedirs(DATA_DIR)
    return os.path.join(DATA_DIR, filename)

def load_csv(filename: str) -> List[Dict[str, str]]:
    """Loads a CSV file and returns list of dictionaries."""
    filepath = get_csv_path(filename)
    if not os.path.exists(filepath):
        return []
    
    results = []
    with open(filepath, mode="r", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        for row in reader:
            results.append(dict(row))
    return results

def write_csv(filename: str, data: List[Dict[str, Any]], fieldnames: List[str]):
    """Overwrites or creates a CSV file with the provided data."""
    filepath = get_csv_path(filename)
    with open(filepath, mode="w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        for row in data:
            # Clean row data matching fieldnames
            clean_row = {k: str(row.get(k, "")) for k in fieldnames}
            writer.writerow(clean_row)

def append_csv(filename: str, row: Dict[str, Any], fieldnames: List[str]):
    """Appends a single row to a CSV file, creating it if it doesn't exist."""
    filepath = get_csv_path(filename)
    file_exists = os.path.exists(filepath) and os.path.getsize(filepath) > 0
    
    with open(filepath, mode="a", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        if not file_exists:
            writer.writeheader()
        clean_row = {k: str(row.get(k, "")) for k in fieldnames}
        writer.writerow(clean_row)
