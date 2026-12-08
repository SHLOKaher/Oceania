# Oceania — AI-Powered Ocean Intelligence Platform

Oceania is an advanced ocean intelligence platform integrating global 2D/3D ocean visualization, Copernicus Marine data layers, in-situ ARGO profiling float discovery, analytical time-series graphs, and an ocean-focused conversational AI assistant.

---

## 🌊 Project Overview

Oceania provides oceanographers, researchers, climate analysts, and marine decision-makers with an immersive interface to interactively explore multi-dimensional oceanographic datasets:

- **Interactive 2D/3D Global Ocean Visualization**: CesiumJS-powered high-performance globe and planar map projection.
- **Physical & Biogeochemical Ocean Variables**: Sea Surface Temperature (SST), Salinity, Currents / Velocity, Sea Surface Height (SSH), and Chlorophyll-a.
- **In-Situ ARGO Float Discovery**: Global observation network visualization and depth profile extraction (0–2000m).
- **Temporal Analysis**: Timeline scrubbing and historical/near-real-time comparisons.
- **Ocean AI Copilot**: Intelligent assistant capable of synthesizing ocean data and running contextual queries.

---

## 📍 Current Development Stage: Step 1

> **Current Status**: **Step 1 — Project Initialization & Application Shell**

### Capabilities in Step 1:
- Foundation directory and modular package structure established.
- FastAPI backend application with configuration management and health check endpoints.
- High-aesthetic scientific deep-space dark theme shell (`index.html`, `style.css`, `main.js`).
- UI placeholders for the 6 primary components:
  1. 3D Globe / 2D Map Hero Viewport (CesiumJS container)
  2. Left Variable Navigation (SST, Salinity, Currents, SSH, Chlorophyll, ARGO)
  3. Right Dynamic Legend (Colormap gradient, units, opacity slider)
  4. Bottom Timeline Scrubber (Playback controls, UTC timestamp, resolution selector)
  5. Top Display Settings (3D/2D projection toggle, ocean depth level selector)
  6. Floating AI Assistant Widget ("Oceania Copilot" dockable drawer)

---

## 🚀 Quickstart & Setup Guide

### 1. Prerequisites
- **Python 3.10+** (Python 3.12 recommended)
- Modern Web Browser (Chrome, Edge, Firefox, or Safari)

### 2. Create Python Virtual Environment

#### On Windows (PowerShell):
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

#### On Linux / macOS:
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables (Optional)
```powershell
# Copy example environment configuration
Copy-Item .env.example .env
```
*(No API keys are required for Step 1)*

### 5. Run Oceania with Uvicorn
```powershell
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

---

## 🌐 Accessing the Application

Once Uvicorn has started, access the application at:

- **Interactive Application Shell**: [http://127.0.0.1:8000/](http://127.0.0.1:8000/)
- **System Health Endpoint**: [http://127.0.0.1:8000/api/health](http://127.0.0.1:8000/api/health)
- **Interactive OpenAPI Documentation**: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

---

## 📂 Repository Structure

```
Oceania/
│
├── app/
│   ├── __init__.py
│   ├── main.py                     # FastAPI application entrypoint
│   ├── core/
│   │   ├── __init__.py
│   │   └── config.py               # Application settings & environment loader
│   ├── api/
│   │   ├── __init__.py
│   │   └── health.py               # Health check router (/api/health)
│   ├── static/
│   │   ├── css/
│   │   │   └── style.css           # Deep-space glassmorphism design system
│   │   ├── js/
│   │   │   └── main.js             # Shell controller & Cesium viewport setup
│   │   └── assets/
│   │       └── .gitkeep
│   └── templates/
│       └── index.html              # Primary scientific application shell
│
├── metadata/                       # Ocean variable & dataset metadata definitions
├── tests/                          # Automated test suite
│   ├── __init__.py
│   └── test_health.py              # Health check & route tests
├── scripts/                        # Utility & data acquisition scripts
├── data/                           # Local ocean data storage (future)
├── cache/                          # Response and raster cache (future)
│
├── .env.example                    # Environment template
├── .gitignore                      # Git ignore specifications
├── requirements.txt                # Python package dependencies
└── README.md                       # Documentation
```

---

## 🧪 Running Automated Tests

Run the test suite with `pytest`:
```bash
pytest tests/
```
