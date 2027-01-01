#!/usr/bin/env python3
"""Initialize the OSINT database."""
from pathlib import Path
from db import init_db
import sqlite3

db_path = Path("osint.db")
init_db(db_path)
print("Database initialized successfully")

# Verify tables were created
conn = sqlite3.connect(str(db_path))
tables = conn.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name").fetchall()
print(f"Tables created: {len(tables)}")
for table in tables:
    print(f"  - {table[0]}")
conn.close()
