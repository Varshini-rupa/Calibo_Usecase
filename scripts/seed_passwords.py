"""
seed_passwords.py
─────────────────────────────────────────────────────────────────
One-time script to seed the 'password_hash' column into
customers.csv and employees.csv for the new JWT Auth layer.

Sets all passwords to 'hdfc@1234'
"""

import os
import sys

# Add project root to sys.path
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from app.backend.utils.auth_utils import hash_password
from app.backend.utils.csv_loader import load_csv, write_csv

DATA_DIR = os.path.join(project_root, "data")
DEFAULT_PASSWORD = "hdfc@1234"

def seed_passwords():
    print(f"Generating bcrypt hash for '{DEFAULT_PASSWORD}'...")
    pwd_hash = hash_password(DEFAULT_PASSWORD)
    print(f"Generated hash: {pwd_hash}")

    # Seed Customers
    cust_path = os.path.join(DATA_DIR, "customers.csv")
    if os.path.exists(cust_path):
        print(f"Processing {cust_path}...")
        customers = load_csv("customers.csv")
        if customers:
            fields = list(customers[0].keys())
            if "password_hash" not in fields:
                fields.append("password_hash")
            
            for c in customers:
                if not c.get("password_hash"):
                    c["password_hash"] = pwd_hash
                    
            write_csv("customers.csv", customers, fields)
            print(f"Seeded {len(customers)} customers.")
    
    # Seed Employees
    emp_path = os.path.join(DATA_DIR, "employees.csv")
    if os.path.exists(emp_path):
        print(f"Processing {emp_path}...")
        employees = load_csv("employees.csv")
        if employees:
            fields = list(employees[0].keys())
            if "password_hash" not in fields:
                fields.append("password_hash")
            
            for e in employees:
                if not e.get("password_hash"):
                    e["password_hash"] = pwd_hash
                    
            write_csv("employees.csv", employees, fields)
            print(f"Seeded {len(employees)} employees.")

    # Seed Hospitals
    hosp_path = os.path.join(DATA_DIR, "hospitals.csv")
    if os.path.exists(hosp_path):
        print(f"Processing {hosp_path}...")
        hospitals = load_csv("hospitals.csv")
        if hospitals:
            fields = list(hospitals[0].keys())
            if "password_hash" not in fields:
                fields.append("password_hash")
            
            for h in hospitals:
                if not h.get("password_hash"):
                    h["password_hash"] = pwd_hash
                    
            write_csv("hospitals.csv", hospitals, fields)
            print(f"Seeded {len(hospitals)} hospitals.")

if __name__ == "__main__":
    seed_passwords()
    print("Seed complete.")
