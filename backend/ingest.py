import asyncio
import websockets
import json
import ssl
import sys
import os
import requests # Added for backfill

# --- Import Logic ---
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.append(current_dir)

try:
    from storage import insert_tick
except ImportError:
    from backend.storage import insert_tick

# Binance Configuration
BINANCE_WS_URL = "wss://stream.binance.com:9443/stream?streams="
BINANCE_API_URL = "https://api.binance.com/api/v3/aggTrades"
SYMBOLS = ["btcusdt", "ethusdt", "solusdt"] 

# Create the stream string: btcusdt@trade/ethusdt@trade
STREAMS = "/".join([f"{s}@trade" for s in SYMBOLS])
WEBSOCKET_ADDRESS = f"{BINANCE_WS_URL}{STREAMS}"

def backfill_data():
    """Fetches historical snapshot via REST API to warm up the DB."""
    print("⏳ Warming up database with historical data...")
    
    for symbol in SYMBOLS:
        try:
            # Fetch last 1000 trades
            print(f"   Fetching snapshot for {symbol}...", end=" ")
            params = {"symbol": symbol.upper(), "limit": 1000}
            resp = requests.get(BINANCE_API_URL, params=params, timeout=10)
            data = resp.json()
            
            count = 0
            for t in data:
                # aggTrades format: T=timestamp, p=price, q=quantity
                insert_tick(symbol, t['T'], float(t['p']), float(t['q']))
                count += 1
            print(f"✅ Loaded {count} trades.")
            
        except Exception as e:
            print(f"❌ Failed: {e}")
            
    print("✨ Warmup complete. Starting Real-time Stream.\n")

async def consume_trades():
    ssl_context = ssl.create_default_context()
    
    while True:
        try:
            print(f"🔌 Connecting to Binance WebSocket...")
            async with websockets.connect(WEBSOCKET_ADDRESS, ssl=ssl_context) as ws:
                print("🟢 Connected! Streaming trades...")
                
                while True:
                    msg = await ws.recv()
                    data = json.loads(msg)
                    
                    # Multiplex format: {"stream": "...", "data": {...}}
                    if 'data' in data:
                        tick = data['data']
                        if tick['e'] == 'trade':
                            sym = tick['s'].lower()
                            ts = tick['T']
                            price = float(tick['p'])
                            qty = float(tick['q'])
                            
                            insert_tick(sym, ts, price, qty)
                            
        except Exception as e:
            print(f"⚠️ Connection Lost: {e}. Reconnecting in 5s...")
            await asyncio.sleep(5)

if __name__ == "__main__":
    try:
        # 1. Run Backfill first (Synchronous)
        backfill_data()
        
        # 2. Start WebSocket (Asynchronous)
        asyncio.run(consume_trades())
    except KeyboardInterrupt:
        print("\n🛑 Stopped by user.")