# Oceania — System Architecture & Scientific Data Contracts

## 1. Overview & Core Mission
**Oceania** is an AI-powered global ocean intelligence and 3D/2D scientific visualization platform. It integrates authentic physical and biogeochemical ocean datasets from the **European Union Copernicus Marine Service (CMEMS)** and in-situ autonomous profiling observations from the **Global Data Assembly Centre (GDAC) ARGO Array**.

### Primary Invariants
1. **The Globe is the Hero**: The interactive CesiumJS globe dominates $>80\%$ of the viewport. All scientific controls, analytics panels, and AI assistants operate as floating, collapsible, non-intrusive instruments.
2. **Zero Scientific Fabrication**: No synthetic value may be presented as real data. If an observation or model variable is unavailable, the system returns `null` or `NO_DATA` rather than interpolating or generating estimates silently.
3. **Lossless Provenance & QC Preservation**: All data points retain original numeric Quality Control flags (ARGO QC $0, 1, 2, 3, 4, 9$), data modes ($R, D, A$), CF standard names, dataset IDs, and machine-readable provenance blocks.

---

## 2. Layered Architecture

```
┌────────────────────────────────────────────────────────────────────────────────────────┐
│                                FRONTEND CLIENT (CesiumJS)                              │
│  • GlobeEngine (globe.js)      • Variable & Layer Manager (layers.js, variables.js)    │
│  • ARGO Layer (argo.js)        • Scientific Workspace (analytics.js, charts.js)       │
│  • Timeline (timeline.js)      • AI Scientific Copilot (copilot.js)                    │
│  • Export Instrument (export.js)                                                       │
└───────────────────────────────────────────┬────────────────────────────────────────────┘
                                            │ HTTP / JSON / Streams
                                            ▼
┌────────────────────────────────────────────────────────────────────────────────────────┐
│                                 FASTAPI API GATEWAY                                    │
│  • /api/health   • /api/copernicus/*   • /api/argo/*   • /api/analytics/*              │
│  • /api/query    • /api/export/*       • /api/chat                                     │
│  • Middleware: Request-ID tracking, uniform error envelope, latency logging            │
└──────────────┬────────────────────────────┬────────────────────────────┬───────────────┘
               │                            │                            │
               ▼                            ▼                            ▼
┌─────────────────────────────┐ ┌───────────────────────────┐ ┌──────────────────────────┐
│     ANALYTICS ENGINE        │ │      QUERY ENGINE         │ │   SCIENTIFIC COPILOT     │
│  • Profile Analysis         │ │  • SpatialFilter (BBOX, R)│ │  • Closed Command Enum   │
│  • Point Time Series        │ │  • TemporalFilter (ISO)   │ │  • CommandDispatcher     │
│  • ARGO x Copernicus Match  │ │  • DepthFilter (dbar/m)   │ │  • CitationValidator    │
│  • Transect Cross-Sections  │ │  • QC & Data Mode Filters │ │  • Grounded ChatService  │
└──────────────┬──────────────┘ └─────────────┬─────────────┘ └──────────────────────────┘
               │                              │
               ▼                              ▼
┌────────────────────────────────────────────────────────────────────────────────────────┐
│                              DATA PROVIDER ACCESS LAYER                                │
│  ┌────────────────────────────────────────┐ ┌────────────────────────────────────────┐ │
│  │         Copernicus Marine Layer        │ │            ARGO In-Situ Layer          │ │
│  │ • CopernicusMarineDriver               │ │ • ArgoInventoryManager                 │ │
│  │ • CopernicusInventoryManager           │ │ • ArgoAccessDispatcher                 │ │
│  │ • ServiceAccessDispatcher (WMTS/Zarr)  │ │ • Trajectory & Profile Parsers         │ │
│  └────────────────────────────────────────┘ └────────────────────────────────────────┘ │
└───────────────────────────────────────────┬────────────────────────────────────────────┘
                                            │
                                            ▼
┌────────────────────────────────────────────────────────────────────────────────────────┐
│                              STORAGE & METADATA CACHE                                  │
│  • Authentic STAC Cache (metadata/copernicus/fixtures/authentic/)                      │
│  • Authentic ARGO Data (data/argo/fixtures/authentic/)                                 │
│  • Quarantined Synthetic Fixtures (metadata/copernicus/fixtures/synthetic/) [ISOLATED]  │
│  • Secure Exports (data/exports/) [Atomic writes, 24h retention, path traversal guard] │
└────────────────────────────────────────────────────────────────────────────────────────┘
```

---

## 3. Data Provenance & Authenticity Tiers

### Runtime Provenance Hierarchy
Oceania operates under a strict 3-tier provenance hierarchy for Copernicus data:
1. `AUTHENTIC_STAC` / `AUTHENTIC_LIVE`: Direct query to live `stac.marine.copernicus.eu` endpoints.
2. `VERIFIED_OFFLINE_FIXTURE`: Authenticated offline cache harvested from official STAC catalogues.
3. `UNAVAILABLE` (`503 Service Unavailable` / `404 Not Found` with explicit `NO_VERIFIED_DATA`): When neither live STAC nor authentic cache is reachable.

> [!IMPORTANT]
> **Synthetic Development Quarantine**: Synthetic development fixtures (`fixtures/synthetic/`) are tagged `provenance_tier: "synthetic_dev_fixture"`, `is_synthetic: true`, `authoritative: false` and are strictly excluded from scientific runtime queries, exports, and analytics.

### Analytical Data Classifications
- `OBSERVATION`: Direct in-situ physical measurement (e.g. ARGO CTD temperature/salinity sensor).
- `MODEL`: Numerical simulation or reanalysis output (e.g. Copernicus Global Physics 3D thetao model).
- `DERIVED`: Mathematical calculations performed across datasets (e.g. ARGO $\times$ Copernicus colocation residual $\Delta$).
- `INTERPOLATED`: Explicitly marked mathematical interpolation when specifically requested.

---

## 4. Provider Separation

### A. ARGO In-Situ Provider (`app/argo/`)
- Manages autonomous float array index, platform metadata, cycle trajectories, and ascending vertical CTD profiles.
- Preserves sensor standard fields: `temperature_c`, `salinity_psu`, `oxygen_umol_kg`, `chlorophyll_mg_m3`, `pressure_dbar`, `depth_m`.
- Preserves numeric QC flags ($0=\text{No QC}$, $1=\text{Good}$, $2=\text{Probably Good}$, $3=\text{Probably Bad}$, $4=\text{Bad}$, $5=\text{Changed}$, $8=\text{Interpolated}$, $9=\text{Missing}$) and data modes ($R=\text{Real-time}$, $D=\text{Delayed}$, $A=\text{Adjusted}$).

### B. Copernicus Marine Provider (`app/copernicus/`)
- Manages STAC catalogue ingestion, dataset metadata, service representations (`wmts`, `original-files`, `arco-geo-series`, `arco-time-series`), and variable mappings.
- Resolves all 13 canonical Oceania variables (`temperature`, `salinity`, `temp_anomaly`, `currents`, `ssh`, `waves`, `chlorophyll`, `oxygen`, `acidity`, `biomass`, `wind`, `sea_ice`, `argo`) to official CMEMS dataset IDs and CF standard names.

### C. Scientific Analytics Engine (`app/analytics/`)
- Consumes public interfaces of ARGO and Copernicus without mutating provider internals.
- **Vertical Profiles**: Pressure-indexed vertical curves with reverse Y-axis.
- **Point Time Series**: Multi-temporal sampling at arbitrary globe coordinates.
- **Colocated Comparison**: Spatial ($\le 50\text{km}$) and temporal ($\le 24\text{h}$) matching between in-situ observations and model slices.
- **Depth Transects**: Multi-waypoint vertical depth cross-sections with cumulative geodesic distances.

### D. Advanced Query Engine (`app/query/`)
- **Spatial Filtering**: Haversine distance for point+radius, bounding box filtering with antimeridian ($180^\circ / -180^\circ$) support, strict coordinate boundary checks ($-90 \le \text{lat} \le 90$, $-180 \le \text{lon} \le 180$).
- **Temporal Filtering**: ISO-8601 parsing with timezone awareness and strict `start_time <= end_time` validation.
- **Depth Filtering**: Preserves provider-native pressure (`dbar`) and depth (`m`).
- **Resource Safeguards**: Enforces maximum synchronous limit (`MAX_SYNCHRONOUS_QUERY_RECORDS = 2500`), returning `QUERY_TOO_LARGE` (HTTP 413) instead of memory-exhausting bulk extraction.

### E. Scientific Exporter (`app/export/`)
- **CSV**: Scientifically explicit columns, native QC flags, and provenance header comments.
- **JSON**: Hierarchical structured trace containing query parameters, records, and provenance blocks.
- **NetCDF**: CF-1.8 compliant NetCDF4/HDF5 datasets generated via `xarray` + `h5netcdf`, containing standard coordinate dimensions (`time`, `depth`, `latitude`, `longitude`), CF standard names, units, QC variables, and global attributes.
- **Security & Storage**: Atomic file writes via temporary files, 24-hour retention cleanup, and strict path traversal protection.

### F. AI Conversational Copilot (`app/ai/`)
- Operates as a data-grounded scientific copilot with server-side validation against a closed command vocabulary:
  - `setVariable`, `setDate`, `setDepth`, `setSceneMode`, `panTo`, `selectFloat`, `toggleTrajectory`, `openAnalyticsWorkspace`, `closeAnalyticsWorkspace`, `setColorblindMode`.
- Strictly rejects unknown commands, malformed parameters, invalid coordinates, and invented float/profile IDs.
- Validates citations against trusted scientific domain whitelists (`marine.copernicus.eu`, `argo.ucsd.edu`, `coriolis.eu.org`, `nodc.noaa.gov`, `cfconventions.org`) with TTL caching.

---

## 5. Frontend State & UI Architecture

### Authoritative State (`window.appState`)
- Single reactive state manager using publish/subscribe pattern.
- Key properties: `currentVariable`, `currentDepth`, `currentDate`, `sceneMode`, `selectedArgoFloat`, `selectedLocation`, `layerOpacity`, `layerVisible`, `colorblindMode`, `argoTrajectoryEnabled`.
- Clean unmounting: switching layers destroys existing Cesium primitives and Chart.js instances to ensure zero memory leakage.

---

## 6. Security, Hardening & Error Handling
- **Request Tracking**: Every request is assigned a unique `X-Request-ID` and logged with execution latency (`X-Response-Time-Ms`).
- **Uniform Error Envelope**:
  ```json
  {
    "error": {
      "code": "INVALID_SCIENTIFIC_QUERY",
      "message": "Latitude 105.0 is outside valid range [-90.0, 90.0]",
      "details": null,
      "request_id": "req_14098fd2b0",
      "timestamp": "2026-08-22T05:16:57.003232+00:00"
    }
  }
  ```
- **Prompt Injection Defense**: Filters instruction-override patterns (`ignore previous instructions`, `system prompt`, `eval(`, `exec(`) and restricts output to closed commands.
