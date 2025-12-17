from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
import pandas as pd
import sys
import os

# --- Robust Import Setup ---
# Allows running as `python backend/app.py` OR `python -m backend.app`
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.append(current_dir)

try:
    from storage import fetch_raw_ticks, setup_database
    from analytics import resample_ticks, calculate_ols_metrics, calculate_rolling_correlation, perform_adf_test
except ImportError:
    from backend.storage import fetch_raw_ticks, setup_database
    from backend.analytics import resample_ticks, calculate_ols_metrics, calculate_rolling_correlation, perform_adf_test

app = FastAPI(title="Quant Analytics API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

setup_database()

@app.get("/")
def health_check():
    return {"status": "ok"}

@app.get("/api/ohlc")
def get_ohlc(symbol: str, timeframe: str = "1T", limit: int = 1000):
    # Fetch ample data to handle resampling
    raw = fetch_raw_ticks(symbol.lower(), limit=limit * 50)
    
    if raw.empty:
        # Check if DB has ANY data for debug
        raise HTTPException(status_code=404, detail=f"No data found for {symbol}. Is ingest.py running?")

    df = resample_ticks(raw, timeframe)
    
    if df.empty:
         raise HTTPException(status_code=404, detail="Insufficient data for timeframe")

    df = df.reset_index()
    return df.tail(limit).to_dict('records')

@app.get("/api/analytics")
def get_analytics(symbol_y: str, symbol_x: str, timeframe: str = "1T", window: int = 60, limit: int = 1000):
    
    # 1. Fetch
    raw_y = fetch_raw_ticks(symbol_y.lower(), limit=limit * 50)
    raw_x = fetch_raw_ticks(symbol_x.lower(), limit=limit * 50)
    
    if raw_y.empty or raw_x.empty:
        raise HTTPException(status_code=404, detail="No data for symbols")

    # 2. Resample
    ohlc_y = resample_ticks(raw_y, timeframe)['close'].to_frame('Y')
    ohlc_x = resample_ticks(raw_x, timeframe)['close'].to_frame('X')

    # 3. Calculate
    metrics = calculate_ols_metrics(ohlc_y, ohlc_x, window=window)
    corr = calculate_rolling_correlation(ohlc_y, ohlc_x, window=window)
    
    # 4. Merge
    final = metrics.join(corr, how='inner')
    
    if final.empty:
        raise HTTPException(status_code=404, detail="Not enough data for rolling window")

    # 5. ADF Test (on the last 100 points of spread for relevance)
    adf = perform_adf_test(final['Spread'].tail(100))

    final = final.reset_index()
    final.columns = ['timestamp'] + list(final.columns[1:])
    
    return {
        "metrics": final.tail(limit).to_dict('records'),
        "adf_test": adf
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)