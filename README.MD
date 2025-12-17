# ⚡ Real-Time Quantitative Analytics Dashboard

---

## 📖 Project Overview

This project is a **prototype for a High-Frequency Trading (HFT) Analytics Stack**, demonstrating an end-to-end quantitative pipeline for **pairs trading and cointegration analysis**.

The system ingests **real-time market data from Binance**, stores it efficiently, computes **statistical arbitrage metrics on-the-fly**, and visualizes trading signals in an interactive dashboard.

The primary objective is to **identify cointegrated asset pairs** (e.g., BTC vs ETH) and detect **mean-reversion opportunities** when the spread deviates significantly from its historical equilibrium (Z-Score divergence).

---

## 🚀 Key Features

* **Real-Time Market Data** via Binance WebSocket streams
* **Tick-Level Storage** with concurrent read/write support
* **Vectorized Quant Analytics** (low-latency calculations)
* **Cointegration & Pairs Trading Signals**
* **Interactive Dashboard** with live alerts and exports

---

## 🏗️ System Architecture

The system follows a **Microservices-lite architecture**, ensuring modularity and loose coupling between ingestion, analytics, and visualization layers.

![img](docs\SYS_ARCHI.png)


---

## 🧩 Component Breakdown

### 🔹 Ingestion Service (`ingest.py`)

**Role**
Dedicated asynchronous worker responsible for market data ingestion.

**Features**

* Maintains persistent Binance WebSocket connection
* Optional historical warm-up on startup
* Automatic reconnection with exponential backoff
* Writes raw ticks to shared storage

**Design Choice**
Decoupled from the API to ensure uninterrupted data collection even if the backend or frontend restarts.

---

### 🔹 High-Performance Storage (`storage.py`)

**Role**
Centralized data access layer shared by all services.

**Optimizations**

* SQLite with **Write-Ahead Logging (WAL)** enabled
* Allows one high-frequency writer and multiple concurrent readers
* Schema designed for time-series access patterns

---

### 🔹 Analytics Engine (`analytics.py`)

**Role**
Pure mathematical core containing stateless analytics functions.

**Optimizations**

* Vectorized Pandas rolling operations
* Replaced slow iterative loops
* Reduced rolling window computation latency from ~200ms → ~5ms

---

### 🔹 Backend API (`app.py`)

**Role**
FastAPI server exposing analytics via REST endpoints.

**Endpoints**

* `/api/ohlc` – Resampled OHLC candles
* `/api/analytics` – Hedge ratio, spread, Z-score, correlation, ADF
* `/api/export` – Raw tick data export

---

### 🔹 Visualization Layer (`streamlit_app.py`)

**Role**
Trader-facing interactive dashboard.

**Features**

* Live candlestick charts (Plotly)
* Spread & Z-score visualization
* Rolling correlation plots
* Real-time alerts when Z-score exceeds threshold
* CSV export of raw tick data

---

## 📊 Analytics Methodology

### 1️⃣ Resampling

Raw tick data is aggregated into OHLC candles using **VWAP (Volume Weighted Average Price)** where applicable.

---

### 2️⃣ Rolling OLS Regression

Dynamic hedge ratio (β) is calculated using:

[ \beta = \frac{Cov(Y, X)}{Var(X)} ]

---

### 3️⃣ Spread Calculation

[ Spread = Y - (\beta \times X + \alpha) ]

---

### 4️⃣ Z-Score (Trading Signal)

[ Z = \frac{Spread - \mu_{spread}}{\sigma_{spread}} ]

Z-Score highlights statistically significant deviations from equilibrium.

---

### 5️⃣ Stationarity Test

An **Augmented Dickey-Fuller (ADF)** test is applied on the spread to confirm mean reversion (cointegration).

---

## ⚙️ Installation & Setup

### Prerequisites

* Python **3.10+**

---

### 1️⃣ Install Dependencies

```bash
pip install fastapi uvicorn websockets pandas numpy statsmodels streamlit plotly requests
```

---

### 2️⃣ Run the Application (Important)

The system requires **three parallel processes**. Open **three terminal windows** in the project root (`Code/`).

---

#### 🟢 Terminal 1: Data Ingestor (Background Service)

Fetches historical data (if enabled) and starts live tick streaming.

```bash
python backend/ingest.py
```

Wait until you see connection confirmation and live tick activity.

---

#### 🟢 Terminal 2: Backend API (Analytics Server)

Exposes HTTP endpoints for the frontend.

```bash
python -m uvicorn backend.app:app --host 0.0.0.0 --port 8000
```

Verify:

* API root → [http://localhost:8000](http://localhost:8000)
* Swagger UI → [http://localhost:8000/docs](http://localhost:8000/docs)

---

#### 🟢 Terminal 3: Frontend Dashboard

Launches the Streamlit UI in your browser.

```bash
streamlit run frontend/streamlit_app.py
```

Open:

```
http://localhost:8501
```

---

## 🖼️ Dashboard Preview

>![img](docs\DASHBOARD.png)


* **Live Candlestick Charts** – BTC & ETH price action
* **Z-Score Alert Panel** – highlights trading signals
* **Correlation & ADF Results** – statistical validation



---

## 🧠 Design Philosophy & Scalability

Although implemented as a local prototype, the architecture supports a clear path to production.

### Modularity

* Ingestor, API, and Frontend are isolated
* Each component can be containerized independently

### Extensibility

* Adding new exchanges only requires a new ingestion script
* Analytics and UI remain unchanged

### Scalability

* **Database**: SQLite → PostgreSQL / TimescaleDB
* **Communication**: Polling → Redis Pub/Sub or Kafka
* **Frontend**: Streamlit → React + WebSockets

---

## 🤖 AI Usage Transparency

In compliance with assignment requirements:

* **ChatGPT**
  Used for architectural reasoning, quant methodology validation, and debugging system-level issues.

* **Gemini**
  Used for Streamlit UI scaffolding and debugging Pandas datetime-related edge cases.

All final design decisions, implementations, and validations were performed manually.

---

## 👤 Submission

**Submitted by:** mANDAR rAJENDRA kELKAR
