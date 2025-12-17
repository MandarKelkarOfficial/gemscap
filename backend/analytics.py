import pandas as pd
import numpy as np
from statsmodels.tsa.stattools import adfuller

def resample_ticks(raw_data: pd.DataFrame, timeframe: str) -> pd.DataFrame:
    """Resamples raw ticks to OHLC (Open, High, Low, Close, Volume)."""
    if raw_data.empty:
        return pd.DataFrame()

    # FIX: Handle Pandas FutureWarning ('T' is deprecated, use 'min')
    # This automatically converts '1T' -> '1min', '5T' -> '5min'
    if 'T' in timeframe:
        timeframe = timeframe.replace('T', 'min')

    # VWAP Calculation for 'Close'
    price_vol = raw_data['price'] * raw_data['volume']
    
    # Resample Open, High, Low
    ohlc = raw_data['price'].resample(timeframe).agg({
        'open': 'first',
        'high': 'max',
        'low': 'min'
    })
    
    # Calculate VWAP Close
    vol_sum = raw_data['volume'].resample(timeframe).sum()
    pv_sum = price_vol.resample(timeframe).sum()
    ohlc['close'] = pv_sum / vol_sum
    
    # Fallback to simple close if volume is 0 (no trades in that interval)
    simple_close = raw_data['price'].resample(timeframe).last()
    ohlc['close'] = ohlc['close'].fillna(simple_close)
    
    ohlc['volume'] = vol_sum
    
    return ohlc.dropna()

def calculate_ols_metrics(df_y: pd.DataFrame, df_x: pd.DataFrame, window: int = 60) -> pd.DataFrame:
    """
    Calculates rolling OLS metrics (Hedge Ratio, Spread, Z-Score) using 
    Vectorized Rolling Statistics (Fast) instead of looped statsmodels (Slow).
    """
    # 1. Align Data
    data = pd.concat([df_y, df_x], axis=1).dropna()
    data.columns = ['Y', 'X']

    if data.empty:
        return pd.DataFrame()

    # 2. Vectorized Rolling OLS: Beta = Cov(x,y) / Var(x)
    rolling_cov = data['Y'].rolling(window=window).cov(data['X'])
    rolling_var = data['X'].rolling(window=window).var()
    
    data['Hedge_Ratio'] = rolling_cov / rolling_var
    
    # Alpha = Mean(y) - Beta * Mean(x)
    rolling_mean_y = data['Y'].rolling(window=window).mean()
    rolling_mean_x = data['X'].rolling(window=window).mean()
    data['Alpha'] = rolling_mean_y - (data['Hedge_Ratio'] * rolling_mean_x)

    # 3. Calculate Spread
    # Spread = Y - (Beta * X + Alpha)
    data['Spread'] = data['Y'] - (data['Hedge_Ratio'] * data['X'] + data['Alpha'])

    # 4. Calculate Z-Score of the Spread
    spread_mean = data['Spread'].rolling(window=window).mean()
    spread_std = data['Spread'].rolling(window=window).std()
    
    data['Z_Score'] = (data['Spread'] - spread_mean) / spread_std
    
    return data[['Hedge_Ratio', 'Spread', 'Z_Score']].dropna()

def calculate_rolling_correlation(df_y: pd.DataFrame, df_x: pd.DataFrame, window: int = 60) -> pd.DataFrame:
    data = pd.concat([df_y, df_x], axis=1).dropna()
    data.columns = ['Y', 'X']
    corr = data['Y'].rolling(window=window).corr(data['X']).to_frame('Correlation')
    return corr.dropna()

def perform_adf_test(series: pd.Series) -> dict:
    if series.empty or len(series) < 20: # ADF needs sufficient data
        return {"result": "Insufficient data"}
    
    try:
        # Use simple array to avoid index issues
        result = adfuller(series.values, autolag='AIC', regression='c') 
        return {
            'ADF Statistic': float(result[0]),
            'P-Value': float(result[1]),
            'Result': 'Stationary' if result[1] <= 0.05 else 'Non-Stationary'
        }
    except Exception as e:
        return {"result": f"Error: {str(e)}"}