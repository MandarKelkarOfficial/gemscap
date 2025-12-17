import sqlite3
import pandas as pd
import os
from datetime import datetime

# FORCE ABSOLUTE PATH: Ensures app.py and ingest.py share the SAME file
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE_PATH = os.path.join(BASE_DIR, "quant_data.db")

def get_db_connection():
    """Establishes a connection to the SQLite database."""
    conn = sqlite3.connect(DATABASE_PATH, timeout=10) # 10s timeout
    conn.row_factory = sqlite3.Row
    return conn

def setup_database():
    """Creates the necessary tables and enables WAL mode for concurrency."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Enable Write-Ahead Logging (WAL) for better concurrency
    cursor.execute("PRAGMA journal_mode=WAL;")
    
    # Raw trades table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS trades (
        symbol TEXT NOT NULL,
        timestamp TEXT NOT NULL,
        price REAL NOT NULL,
        volume REAL NOT NULL,
        PRIMARY KEY (symbol, timestamp)
    );
    """)
    
    # Index for fast querying
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_symbol_time ON trades (symbol, timestamp);")
    
    conn.commit()
    conn.close()
    print(f"Database setup complete at: {DATABASE_PATH}")

def insert_tick(symbol: str, timestamp: float, price: float, volume: float):
    """Inserts a single trade tick."""
    conn = get_db_connection()
    cursor = conn.cursor()
    # Ensure standard ISO format (always includes microseconds if present, but exact seconds might drop them)
    # We use isoformat() which is standard.
    iso_timestamp = datetime.utcfromtimestamp(timestamp / 1000.0).isoformat()
    
    try:
        cursor.execute(
            "INSERT INTO trades (symbol, timestamp, price, volume) VALUES (?, ?, ?, ?)",
            (symbol, iso_timestamp, price, volume)
        )
        conn.commit()
    except sqlite3.IntegrityError:
        pass 
    finally:
        conn.close()

def fetch_raw_ticks(symbol: str, limit: int = None) -> pd.DataFrame:
    """Fetches raw trade ticks."""
    conn = get_db_connection()
    query = "SELECT timestamp, price, volume FROM trades WHERE symbol = ? ORDER BY timestamp DESC"
    
    params = (symbol,)
    if limit:
         query += f" LIMIT {limit}"
         
    df = pd.read_sql_query(query, conn, params=params)
    conn.close()
    
    if not df.empty:
        # FIX: Use format='mixed' to handle ISO strings that may or may not have microseconds
        # (e.g. "2023-01-01T12:00:00" vs "2023-01-01T12:00:00.123456")
        # This prevents the ValueError when an exact second timestamp is encountered.
        df['timestamp'] = pd.to_datetime(df['timestamp'], format='mixed')
        df = df.set_index('timestamp').sort_index()
    
    return df

# Initialize on import
setup_database()