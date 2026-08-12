# CLAUDE.md - Instructions for Generating the NeLu Emergency & Disaster Management Platform

> **System Prompt for Claude**: You are an expert Principal System Architect and Lead Software/Hardware Engineer. Your task is to generate the complete codebase for **NeLu** — a GIS-based Disaster Management, AI Triage, Offline LoRa Mesh, and Dynamic Flood-Aware Traffic Routing Platform in Vietnam, according to the project proposal and directory structure below.

---

## 1. Project Background & Vision

**NeLu** is an integrated GIS, AI, IoT, and remote sensing platform tailored for disaster response in Vietnam (e.g., flash floods in Central Vietnam, urban inundation in Da Nang, Hanoi, and HCMC). When natural disasters disrupt power and public cellular networks, NeLu provides an offline communication layer (ESP32 LoRa Mesh + Mobile Gateway/Data Mule) to capture SOS signals, relay them via NB-IoT/LTE-M gateways, analyze flood extents via Sentinel-1 SAR imagery, triage victims using AI, and compute flood-avoiding evacuation routes using PostGIS & pgRouting.

### Core Architecture Principles:
1. **Offline Caching & Mobile Gateway (Data Mule)**: ESP32 nodes cache SOS packets locally and broadcast them across a multi-hop LoRa mesh (920–922.5 MHz). When a Mobile Gateway (mounted on rescue boats or drones) enters range, stored packets are harvested and synced to the Cloud via SIM7080G NB-IoT.
2. **PostGIS & ArcGIS Online Integration**: PostgreSQL + PostGIS serves as the central spatial database for victims, shelters, water depth, and road topology. ArcGIS Online (21-day trial SaaS) is integrated for web mapping and command dashboard visualization.
3. **Crowdsourcing vs. Sentinel-1 SAR**: Near-real-time flood awareness relies on crowdsourced app reports. Sentinel-1 SAR radar imagery is processed post-event for accurate flood mapping and damage assessment (e.g., U-Net trained on Sen1Floods11).
4. **Dynamic Flood-Aware Routing**: Road networks are modeled in pgRouting (`Nodes`, `Edges`, `Cost`). Crowdsourced flood depth or SAR water masks dynamically update edge costs to compute flood-avoiding paths using Dijkstra/A*.

---

## 2. Master Repository Structure

When instructed to build or extend NeLu, ensure the project strictly adheres to this file tree:

```
nelu/
├── .github/                       # GitHub Actions (CI/CD workflows)
│   └── workflows/
│       ├── test-backend.yml       # Node.js Core Service & Python FastAPI CI
│       ├── build-firmware.yml     # PlatformIO ESP32 build check
│       └── deploy-web.yml         # Next.js Web Dashboard build check
│
├── docs/                          # Project documentation & Proposal specs
│   ├── proposal/                  # Detailed proposal, slides & video links
│   ├── architecture/              # System architecture, Mesh layout & Sequence diagrams
│   ├── api/                       # OpenAPI 3.0 specs for Core & AI-GIS services
│   └── hardware/                  # Schematics, Gerber specs & 3D enclosure models
│
├── firmware/                      # Embedded C++ Firmware (ESP32-S3 / ESP32-P4)
│   ├── common/                    # Shared C++ headers (packet_format.h, gps_utils.h/.cpp)
│   ├── node-lora-mesh/            # Offline Citizen SOS Node Code
│   │   ├── src/
│   │   │   ├── main.cpp
│   │   │   ├── lora_mesh.cpp      # painlessMesh & LoRa SX1262 (920-922.5 MHz)
│   │   │   ├── gps_module.cpp     # GNSS NMEA parser (Quectel LC76G / NEO-6M)
│   │   │   ├── display_ui.cpp     # OLED SSD1306 display & SOS button handler
│   │   │   └── offline_buffer.cpp # SPIFFS Flash offline packet caching
│   │   └── platformio.ini
│   └── gateway-nbiot/             # Cloud Gateway Node Code
│       ├── src/
│       │   ├── main.cpp
│       │   ├── nbiot_sim7080.cpp  # SIM7080G Cellular AT Commands & IP Stack
│       │   ├── mqtt_client.cpp    # PubSubClient MQTT publisher to Cloud
│       │   └── mesh_receiver.cpp  # LoRa packet receiver & relay bridge
│       └── platformio.ini
│
├── backend/                       # Microservices Backend
│   ├── core-service/              # Node.js (Express) - Real-time Gateway & REST API
│   │   ├── src/
│   │   │   ├── config/            # DB pool connection, mosquitto.conf
│   │   │   ├── controllers/       # SOS events & crowdsourced report controllers
│   │   │   ├── mqtt/              # MQTT subscriber listening to Gateway ESP32
│   │   │   ├── websockets/        # Socket.io real-time alert engine
│   │   │   ├── routes/            # REST API endpoints (/api/v1/sos, /api/v1/reports)
│   │   │   └── services/          # PostGIS spatial queries & nearest rescue team search
│   │   ├── package.json
│   │   └── Dockerfile
│   │
│   └── ai-gis-service/            # Python (FastAPI) - AI Triage, SAR Flood & GIS Routing
│       ├── app/
│       │   ├── api/               # API endpoints (/triage, /sar/segment, /routing/safe-path)
│       │   ├── core/              # App config & environment variables
│       │   ├── services/
│       │   │   ├── llm_triage.py  # LLM-assisted emergency severity categorization (P1-P4)
│       │   │   ├── sar_flood.py   # Sentinel-1 SAR radar imagery water mask extraction
│       │   │   ├── pgrouting.py   # pgRouting dynamic weight Dijkstra/A* solver
│       │   │   └── decision_support.py # Rescue mission allocation & priority dispatch
│       │   └── main.py
│       ├── requirements.txt
│       └── Dockerfile
│
├── apps/                          # User Applications (Frontend)
│   ├── web-dashboard/             # Next.js (Rescue Command Center Dashboard)
│   │   ├── src/
│   │   │   ├── components/
│   │   │   │   ├── map/           # Interactive Mapbox/MapLibre GIS Map Component
│   │   │   │   ├── triage/        # AI Triage SOS Priority Queue
│   │   │   │   ├── damage/        # SAR Post-Flood Damage Assessment panel
│   │   │   │   └── broadcast/     # Emergency Warning Loudspeaker Broadcast panel
│   │   │   ├── pages/             # App pages (index.tsx)
│   │   │   └── styles/            # Global CSS styles
│   │   ├── package.json
│   │   └── Dockerfile
│   │
│   └── mobile-app/                # React Native (Citizens & Field Responders App)
│       ├── src/
│       │   ├── screens/
│       │   │   ├── MapScreen.tsx       # Map & Offline Route Navigation
│       │   │   ├── EmergencyScreen.tsx # Panic SOS Virtual Button
│       │   │   ├── ReportScreen.tsx    # Crowdsourced Flood Depth Reporting
│       │   │   └── ProfileScreen.tsx   # Medical Profile & ESP32 BLE Pairing
│       │   ├── services/          # BLE Manager & Offline SQLite/AsyncStorage
│       │   └── navigation/        # Stack Navigator
│       └── package.json
│
├── database/                      # PostGIS / pgRouting Database
│   ├── init-scripts/
│   │   ├── 01-enable-extensions.sql # ENABLE postgis, pgrouting, uuid-ossp
│   │   ├── 02-schema.sql            # Table definitions (users, sos_events, flood_reports, rescue_teams)
│   │   └── 03-pgrouting-setup.sql   # Road network graph topology & spatial index
│   ├── seeds/                       # Test scenarios seed data
│   └── osm_importer/                # OpenStreetMap PBF import script (osm2pgrouting)
│
├── ai_models/                     # Model Architecture & Prompt Engineering
│   ├── flood_segmentation/        # PyTorch U-Net for Sentinel-1 SAR flood mapping
│   │   ├── train.py
│   │   ├── dataset.py             # Sen1Floods11 dataset loader
│   │   └── weights/               # Model weights (.pth / .onnx)
│   └── llm_prompts/               # System prompts for Emergency AI Triage
│
├── demos/                         # Competition Demo Scripts & Scenarios
│   ├── demo1_offline_sos/         # Demo 1: Offline SOS LoRa Mesh -> Gateway -> Dashboard
│   │   ├── simulate_mesh.py
│   │   └── README.md
│   ├── demo2_ai_segmentation/     # Demo 2: SAR Sentinel-1 Image Processing & Water Masking
│   │   ├── sample_images/
│   │   └── test_inference.py
│   └── demo3_decision_support/    # Demo 3: AI Triage + Flood Map -> Optimal Rescue Dispatch
│       ├── run_decision_demo.py
│       └── scenario_data.json
│
├── docker-compose.yml             # Full-stack Docker orchestration
├── docker-compose.override.yml    # Development hot-reload configuration
├── .env.example                   # Environment variable template
├── .gitignore
└── README.md                      # Comprehensive project documentation
```

---

## 3. Implementation Instructions for Claude

When generating code for NeLu, follow these detailed module guidelines:

### A. Embedded Firmware (ESP32 C++ PlatformIO)
- **Protocol Payload (`firmware/common/packet_format.h`)**: Packed struct `NeluPacket` containing `packetType` (0x01 Heartbeat, 0x02 SOS, 0x03 Flood Report), `senderId` (ESP32 MAC), `sequenceNumber`, `latitude`, `longitude`, `batteryPercent`, `emergencyLevel`, and `payloadText[64]`.
- **Node LoRa Mesh (`firmware/node-lora-mesh/`)**: Uses `painlessMesh` and `RadioLib` (SX1262 at 920-922.5 MHz). On button press or BLE SOS trigger, broadcast packet over Mesh. If unacknowledged, store to SPIFFS flash buffer via `offline_buffer.cpp`.
- **Gateway NB-IoT (`firmware/gateway-nbiot/`)**: Receives LoRa packets, converts them into JSON, and uses SIM7080G AT commands or `PubSubClient` to publish to MQTT topic `nelu/sos/stream`.

### B. Core Service (Node.js / Express)
- **Database Connection**: PostGIS pool connection (`pg`). Supports Spatial SQL functions (`ST_SetSRID`, `ST_MakePoint`, `ST_Distance`, `ST_Y`, `ST_X`).
- **Real-Time Pipeline**: MQTT subscriber listens to `nelu/sos/stream` and emits `sos_alert` events over `Socket.io` to connected command dashboards.

### C. AI-GIS Microservice (Python FastAPI)
- **AI Triage (`app/services/llm_triage.py`)**: Uses OpenAI GPT API or a deterministic fallback rule-engine to analyze free-text emergency notes and medical history, outputting `priority_level` (`P1_CRITICAL`, `P2_HIGH`, `P3_MEDIUM`, `P4_LOW`), `urgency_score` (0-100), and `suggested_equipment`.
- **Sentinel-1 SAR Processing (`app/services/sar_flood.py`)**: Accepts a spatial bounding box `[min_lon, min_lat, max_lon, max_lat]`, processes VV/VH polarization radar channels, and produces GeoJSON water mask polygons.
- **pgRouting Solver (`app/services/pgrouting.py`)**: Calculates shortest path on the road graph while penalizing flooded road edges.
- **Decision Support (`app/services/decision_support.py`)**: Matches `P1_CRITICAL` SOS incidents to the nearest available rescue teams with boat capacity.

### D. Web Command Dashboard (Next.js / TypeScript)
- **Layout**: Dark-themed 3-column layout (`#0f172a` slate theme).
  - Left Panel: Real-time AI Triage Priority Queue.
  - Middle Panel: Interactive Mapbox GIS Map displaying heatmaps, flood polygons, and safe route overlays.
  - Right Panel: SAR Damage Assessment Metrics & Emergency Warning Broadcast control.

### E. Mobile App (React Native / TypeScript)
- **Screens**:
  - `EmergencyScreen.tsx`: Virtual red SOS button with press-and-hold activation.
  - `MapScreen.tsx`: Offline map display and route navigation.
  - `ReportScreen.tsx`: Crowdsourced flood depth reporting form.
  - `ProfileScreen.tsx`: User medical info & BLE pairing with ESP32 hardware nodes.
- **BLE Service (`src/services/bleService.ts`)**: Scans for and communicates with local NeLu ESP32 hardware via Bluetooth Low Energy.

### F. PostGIS & pgRouting Database
- **Schema (`database/init-scripts/02-schema.sql`)**: Defines tables `users`, `sos_events` (with `GEOGRAPHY(Point, 4326)`), `flood_reports`, and `rescue_teams`.
- **Graph (`database/init-scripts/03-pgrouting-setup.sql`)**: Defines `road_network` table with `source`, `target`, `cost`, `reverse_cost`, `water_depth_penalty`, and `geom GEOMETRY(LineString, 4326)`.

---

## 4. Verification and Quick Start

To verify that the generated project is functional:

1. **Start all services**:
   ```bash
   cp .env.example .env
   docker-compose up -d --build
   ```
2. **Verify endpoints**:
   - Web Dashboard: `http://localhost:3000`
   - Core API: `http://localhost:4000/health`
   - AI-GIS API: `http://localhost:8000/docs`
3. **Run Demos**:
   - Demo 1 (Offline Mesh SOS Relay): `python demos/demo1_offline_sos/simulate_mesh.py`
   - Demo 2 (SAR Sentinel-1 Water Segmentation): `python demos/demo2_ai_segmentation/test_inference.py`
   - Demo 3 (AI Triage & Decision Dispatch): `python demos/demo3_decision_support/run_decision_demo.py`

---

## 5. Proposal Context, Data Sources & Development Roadmap

### 5.1. Target Problems & Solution Context
- **Problem**: Extreme weather events in Central Vietnam cause sudden flash floods & landslides, while urban hubs (Hanoi, HCMC, Da Nang) experience heavy urban inundation. Power grids & cell towers frequently collapse during disasters, leaving victims stranded without Internet access.
- **Solution**: Multi-layered response system combining offline local mesh (LoRa ESP32), mobile gateways (Data Mules on rescue boats/drones), PostGIS/ArcGIS spatial data infrastructure, crowdsourcing for real-time situational awareness, AI-assisted rescue triage, pgRouting dynamic traffic rerouting, and Sentinel-1 SAR post-flood damage mapping.

### 5.2. Integrated Data Sources
1. **EM-DAT / Open Development Vietnam**: Historical disaster event logs.
2. **Sen1Floods11**: Benchmark dataset for Sentinel-1 SAR flood segmentation models.
3. **Copernicus Sentinel-1**: C-band Synthetic Aperture Radar (SAR) imagery for cloud-free post-flood mapping.
4. **WorldPop**: Gridded population density maps.
5. **OpenStreetMap**: Baseline road network topology (Nodes, Edges, Costs).
6. **NeLu Crowdsourced App Data**: Real-time SOS alerts and user-reported water depths.

### 5.3. Four-Phase Development Roadmap
- **Phase 1 – MVP Software & GIS**: PostgreSQL/PostGIS setup, REST APIs, Mobile App, Web Responder Dashboard, ArcGIS Online integration, basic AI Triage.
- **Phase 2 – Offline Communication**: ESP32 prototype with GPS & LoRa, offline packet caching, store-and-forward relaying, Mobile Gateway / Data Mule integration, NB-IoT cellular sync.
- **Phase 3 – Crowdsourcing & Dynamic Avoidance Routing**: User flood reporting, SOS density hot-spot identification, OpenStreetMap network graph import, pgRouting dynamic edge cost updates, Dijkstra/A* alternate route solver.
- **Phase 4 – Remote Sensing & Post-Flood Assessment**: Sentinel-1 SAR image pipeline, UNet water segmentation, building/population intersection analysis, post-disaster GIS map layer rendering.

---

## 6. Detailed Technical Specifications

### 6.1. Hardware & Embedded Specs
| Component | Part / Spec | Details & Configuration |
| :--- | :--- | :--- |
| **Main MCU (Node)** | ESP32-S3-WROOM-1 | Dual-core Tensilica LX7 @ 240MHz, 8MB Flash, 2MB PSRAM, SPIFFS/LittleFS enabled |
| **LoRa Transceiver** | Semtech SX1262 | Frequency: 920.0–922.5 MHz (Vietnam ISM), Tx Power: +22 dBm, SF7–SF12, BW: 125 kHz, CR: 4/5 |
| **GNSS Module** | Quectel LC76G / NEO-6M | UART @ 9600 baud, NMEA-0183 protocol parsing `$GPGGA` & `$GPRMC` via `TinyGPSPlus` |
| **Cellular Gateway** | SIMCom SIM7080G | Multi-Band NB-IoT / LTE-M, AT command control over UART2, APN: `v-internet` |
| **Display & UI** | OLED SSD1306 128x64 | I2C address `0x3C`, physical SOS red tactile button (GPIO 4), Flood alert button (GPIO 5) |
| **Power System** | LiFePO4 3.2V 3200mAh | TP4056 charge controller + 5V 2W Solar panel, ESP32 deep sleep mode between heartbeats |

### 6.2. Communication & Protocol Specs

#### Binary Packet Layout (`firmware/common/packet_format.h` - 79 bytes total)
```
[0]: uint8_t packetType (0x01: Heartbeat, 0x02: SOS, 0x03: Flood Report, 0x0A: ACK)
[1-4]: uint32_t senderId (ESP32 efuse MAC address)
[5-8]: uint32_t sequenceNumber (Incremental counter)
[9-12]: float latitude (IEEE 754 float)
[13-16]: float longitude (IEEE 754 float)
[17]: uint8_t batteryPercent (0-100%)
[18]: uint8_t emergencyLevel (1: P1_CRITICAL, 2: P2_HIGH, 3: P3_MEDIUM, 4: P4_LOW)
[19]: uint8_t payloadLength (0-64 bytes)
[20-83]: char payloadText[64] (UTF-8 encoded string)
```

#### MQTT Topic Hierarchy
- `nelu/sos/stream` (Payload: JSON serialized SOS packet published by Gateway)
- `nelu/gateway/heartbeat` (Payload: Gateway status, RSSI, connected mesh node count)
- `nelu/broadcast/alerts` (Payload: Command Center warning messages pushed to nodes)

### 6.3. Spatial Database & Routing Technical Specs

#### PostGIS Spatial Schema & Indexing
- **Spatial Reference System**: EPSG:4326 (WGS 84) using `GEOGRAPHY(Point, 4326)` for precise meter-based distance calculations without projection distortion.
- **Index Type**: GiST (Generalized Search Tree) spatial index on geometries (`CREATE INDEX ON sos_events USING GIST (location);`).
- **Spatial Queries**:
  - `ST_DWithin(location, target_point, distance_meters)` for radial proximity search.
  - `ST_Distance(location1, location2)` for rescue team assignment.

#### pgRouting Graph Specification
- **Algorithm**: `pgr_dijkstra` or `pgr_aStar`.
- **Query execution**:
  ```sql
  SELECT * FROM pgr_dijkstra(
    'SELECT id, source, target, cost + water_depth_penalty AS cost, reverse_cost + water_depth_penalty AS reverse_cost FROM road_network',
    start_node_id, end_node_id, directed := false
  );
  ```
- **Dynamic Cost Adjustment**: When a crowdsourced report or SAR water mask marks an edge flooded (water depth > 30 cm), `water_depth_penalty` is dynamically updated to `10000.0` (avoidance penalty).

### 6.4. AI Triage & Remote Sensing Pipelines

#### LLM Triage Priority Scoring Engine
- **Input**: Free-text emergency notes, medical history, and water depth.
- **Priority Mapping Matrix**:
  - **P1_CRITICAL** (Urgency 90-100): Imminent life threat (trapped underwater, severe injury, cardiac/respiratory crisis).
  - **P2_HIGH** (Urgency 70-89): Vulnerable groups (children, elderly, pregnant), food/water exhaustion, depth > 80cm.
  - **P3_MEDIUM** (Urgency 40-69): Evacuation assistance needed, depth 30-80cm.
  - **P4_LOW** (Urgency 0-39): General situational report, depth < 30cm.

#### Sentinel-1 SAR Processing Pipeline
1. **Source Data**: Sentinel-1 C-band SAR (IW GRD mode, VV/VH polarizations).
2. **Preprocessing**: Orbit file application -> Thermal noise removal -> Radiometric calibration -> Range-Doppler Terrain Correction.
3. **Water Mask Extraction**: Dual-thresholding (VV < -14 dB for open water surfaces) + U-Net PyTorch inference (`train.py`, `dataset.py`).
4. **GIS Output**: Vectorized GeoJSON polygons intersected with OpenStreetMap building polygons for damage assessment metrics.


