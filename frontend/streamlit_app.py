import streamlit as st
import pandas as pd
import requests
import plotly.express as px
import plotly.graph_objects as go
import time

# Configuration
API_BASE_URL = "http://localhost:8000/api"
SYMBOLS = ["BTCUSDT", "ETHUSDT", "SOLUSDT"]
TIMEFRAMES = ["1S", "1T", "5T", "15T", "1H"]
ROLLING_WINDOWS = [30, 60, 120, 300]
MAX_LIMIT = 1000

st.set_page_config(layout="wide", page_title="Quant Analytics")
st.title("⚡ Real-Time Cointegration Dashboard")

# --- Sidebar ---
with st.sidebar:
    st.header("Configuration")
    symbol_y = st.selectbox("Asset Y (Target)", SYMBOLS, index=0)
    
    # Smart filter for Asset X
    available_x = [s for s in SYMBOLS if s != symbol_y]
    symbol_x = st.selectbox("Asset X (Hedge)", available_x, index=0)
    
    st.markdown("---")
    # Default to 1T (1 minute) instead of 5T for faster feedback
    timeframe = st.selectbox("Timeframe", TIMEFRAMES, index=1) 
    window = st.selectbox("Rolling Window", ROLLING_WINDOWS, index=1)
    
    st.markdown("---")
    z_threshold = st.slider("Alert Threshold (Z-Score)", 1.0, 4.0, 2.0, 0.1)
    
    auto_refresh = st.checkbox("Auto-Refresh", value=True)
    refresh_rate = st.slider("Rate (s)", 1, 30, 2)

# --- Data Fetching ---

def fetch_data(endpoint, params):
    """Generic fetcher with graceful 404 handling."""
    try:
        response = requests.get(f"{API_BASE_URL}/{endpoint}", params=params)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.HTTPError as e:
        if e.response.status_code == 404:
            return None # Expected "No Data Yet" scenario
        st.error(f"API Error: {e}")
        return None
    except Exception as e:
        st.error(f"Connection Error: Is backend running? {e}")
        return None

# --- Main Logic ---

# Create container for dynamic updates
placeholder = st.empty()

while True:
    with placeholder.container():
        # 1. Fetch OHLC
        col1, col2 = st.columns(2)
        
        # Asset Y Chart
        data_y = fetch_data("ohlc", {"symbol": symbol_y, "timeframe": timeframe, "limit": 200})
        with col1:
            if data_y:
                df_y = pd.DataFrame(data_y)
                # CANDLESTICK CHART FOR Y
                fig_y = go.Figure(data=[go.Candlestick(
                    x=df_y['timestamp'],
                    open=df_y['open'],
                    high=df_y['high'],
                    low=df_y['low'],
                    close=df_y['close'],
                    name=symbol_y
                )])
                fig_y.update_layout(title=f"{symbol_y} Price", xaxis_rangeslider_visible=False, height=400)
                st.plotly_chart(fig_y, use_container_width=True)
            else:
                st.info(f"Waiting for data: {symbol_y}...")

        # Asset X Chart
        data_x = fetch_data("ohlc", {"symbol": symbol_x, "timeframe": timeframe, "limit": 200})
        with col2:
            if data_x:
                df_x = pd.DataFrame(data_x)
                # CANDLESTICK CHART FOR X
                fig_x = go.Figure(data=[go.Candlestick(
                    x=df_x['timestamp'],
                    open=df_x['open'],
                    high=df_x['high'],
                    low=df_x['low'],
                    close=df_x['close'],
                    name=symbol_x
                )])
                fig_x.update_layout(title=f"{symbol_x} Price", xaxis_rangeslider_visible=False, height=400)
                st.plotly_chart(fig_x, use_container_width=True)
            else:
                st.info(f"Waiting for data: {symbol_x}...")

        # 2. Fetch Analytics
        if data_y and data_x:
            analytics = fetch_data("analytics", {
                "symbol_y": symbol_y, "symbol_x": symbol_x, 
                "timeframe": timeframe, "window": window
            })
            
            st.markdown("---")
            
            if analytics:
                metrics = pd.DataFrame(analytics['metrics'])
                adf = analytics['adf_test']
                
                # Top Level Stats
                k1, k2, k3, k4 = st.columns(4)
                last = metrics.iloc[-1]
                
                k1.metric("Hedge Ratio", f"{last['Hedge_Ratio']:.4f}")
                k2.metric("Spread", f"{last['Spread']:.4f}")
                
                # Z-Score with Color Logic
                z_val = last['Z_Score']
                z_color = "normal"
                if abs(z_val) > z_threshold: z_color = "inverse"
                k3.metric("Z-Score", f"{z_val:.2f}", delta_color=z_color)
                
                k4.metric("Stationarity (ADF)", adf.get('Result', 'N/A'))

                # Z-Score Chart
                fig_z = go.Figure()
                fig_z.add_trace(go.Scatter(x=metrics['timestamp'], y=metrics['Z_Score'], name="Z-Score", line=dict(color='#636EFA')))
                fig_z.add_hline(y=z_threshold, line_dash="dot", line_color="red")
                fig_z.add_hline(y=-z_threshold, line_dash="dot", line_color="red")
                fig_z.update_layout(title="Z-Score & Alerts", height=300, margin=dict(l=0, r=0, t=30, b=0))
                st.plotly_chart(fig_z, use_container_width=True)
                
                # Alert Banner
                if abs(z_val) > z_threshold:
                    st.error(f"🚨 TRADING SIGNAL: Z-Score divergence detected ({z_val:.2f})")
                
            else:
                st.warning(f"Collecting enough data for {window}-period rolling analytics...")
        
    if not auto_refresh:
        break
    time.sleep(refresh_rate)