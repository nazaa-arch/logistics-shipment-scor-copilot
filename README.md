# Logistics Shipment-Exception & SCOR AI Copilot

[![CI](https://github.com/nazaa-arch/logistics-shipment-scor-copilot/actions/workflows/ci.yml/badge.svg)](https://github.com/nazaa-arch/logistics-shipment-scor-copilot/actions/workflows/ci.yml) ![Update](https://img.shields.io/badge/label-update%20%7C%202026--12--19-2ea44f) ![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)

**`logistics-shipment-scor-copilot`** is a FastAPI + Next.js supply-chain control tower starter combining Portcast-style shipment anomaly and financial risk detection with **SCOR (Supply Chain Operations Reference)** KPI analytics and actionable AI remediation playbooks.

Its core Python engine (`scor_copilot`) runs on the **Python Standard Library only**—requiring zero `pip install` steps to run the anomaly detector, NLP tracking-note classifier, SCOR KPI calculator, CLI, HTTP API server, and full `unittest` suite—while providing an optional FastAPI adapter and a Next.js + TypeScript dashboard UI.

---

## Key Features

- **Shipment Anomaly & Cost-Risk Detector (`scor_copilot/detector.py`)**
  - Detects ETA drift against planned commitments, container dwell-time anomalies (free-time breach & cohort z-score), missed transshipment connections, documentation discrepancies, and cold-chain temperature excursions.
  - Quantifies financial **Cost-at-Risk ($ USD)** including demurrage & detention (D&D) accrual, SLA holding penalties, spoilage exposure, and reroute surcharges.
- **NLP Tracking-Note & EDI Classifier (`scor_copilot/nlp_classifier.py`)**
  - Parses unstructured carrier remarks and port advisories into categories (`customs_hold`, `port_congestion`, `transshipment_delay`, `detention_demurrage_risk`, `documentation_mismatch`, `temperature_excursion`, `carrier_capacity_roll`, or `on_track`) with calibrated confidence and sentiment-risk scores.
- **SCOR Supply-Chain KPI Engine (`scor_copilot/scor.py`)**
  - Computes SCOR Level-1/2 metrics across **Reliability** (Perfect Order Fulfillment %, On-Time Delivery %, Documentation Accuracy %), **Responsiveness** (Order Fulfillment Cycle Time, Avg Dwell & ETA Drift), **Agility** (Reroute Agility Score), **Cost** (Cost-at-Risk Ratio, D&D Exposure), and a composite **SCOR Health Index (0–100)**.
- **Actionable AI Remediation Copilot (`scor_copilot/recommender.py`)**
  - Maps every exception alert to a prioritized remediation playbook with owner role, SLA window, step-by-step actions, SCOR pillar lift, and estimated cost avoided.
- **Dual Runtime: Zero-Dependency Python Server + Optional FastAPI + Next.js Dashboard**
  - Built-in stdlib HTTP server (`python -m scor_copilot serve`), optional FastAPI wrapper (`scor_copilot/fastapi_app.py`), and Next.js App Router UI (`src/app/page.tsx`) with mirrored TypeScript scoring engine (`src/lib/scorEngine.ts`).

---

## Architecture

```text
logistics-shipment-scor-copilot/
├── scor_copilot/               # Zero-dependency Python core package
│   ├── __init__.py
│   ├── __main__.py             # `python -m scor_copilot` entrypoint
│   ├── models.py               # ShipmentRecord, ExceptionAlert, SCORMetrics, CopilotReport
│   ├── nlp_classifier.py       # Weighted lexicon NLP classifier for carrier remarks
│   ├── detector.py             # Anomaly detection & cost-at-risk estimator
│   ├── scor.py                 # SCOR Level-1/2 KPI calculator
│   ├── recommender.py          # Prioritized remediation playbook generator
│   ├── sample_data.py          # Built-in multi-lane shipment dataset & JSON loader
│   ├── server.py               # Pure-stdlib JSON HTTP server
│   ├── fastapi_app.py          # Optional FastAPI app adapter
│   └── cli.py                  # CLI commands: analyze, classify-note, serve
├── data/
│   └── sample_shipments.json   # Sample shipment input payload
├── tests/                      # Python unittest suite (zero external deps)
│   ├── test_nlp_classifier.py
│   ├── test_detector.py
│   ├── test_scor.py
│   ├── test_recommender.py
│   ├── test_cli.py
│   └── test_server.py
├── src/                        # Next.js + TypeScript starter dashboard
│   ├── lib/
│   │   ├── types.ts
│   │   ├── scorEngine.ts
│   │   └── sampleShipments.ts
│   └── app/
│       ├── layout.tsx
│       ├── globals.css
│       ├── page.tsx
│       └── api/analyze/route.ts
├── package.json
├── tsconfig.json
├── pyproject.toml
├── requirements.txt
└── LICENSE
```

---

## Quick Start (Python Core — Zero Dependencies)

Requires **Python 3.10+**.

### 1. Run the CLI on built-in sample shipments

```bash
python -m scor_copilot analyze
```

Output full structured JSON or load a custom JSON file:

```bash
python -m scor_copilot analyze --input data/sample_shipments.json --json
```

### 2. Classify a carrier tracking note via NLP

```bash
python -m scor_copilot classify-note "Red channel customs hold; HS code mismatch and X-ray inspection" --json
```

### 3. Start the JSON API Server (stdlib)

```bash
python -m scor_copilot serve --host 127.0.0.1 --port 8000
```

Endpoints:
- `GET /health`
- `GET /api/shipments`
- `GET /api/analyze`
- `POST /api/analyze` (body: `{"shipments": [...]}`)
- `POST /api/classify-note` (body: `{"text": "..."}`)

### 4. Optional FastAPI Runtime

```bash
pip install -r requirements.txt
uvicorn scor_copilot.fastapi_app:create_fastapi_app --factory --reload --port 8000
```

---

## Quick Start (Next.js Dashboard)

```bash
npm install
npm run dev
```

Open `http://localhost:3000` to view the SCOR Control Tower UI, filter exception alerts by severity, test the interactive NLP tracking-note classifier, and inspect prioritized remediation playbooks.

---

## Running Tests

```bash
python -m unittest discover -s tests -v
```

All tests use Python's built-in `unittest` module and run without installing any external packages.

---

## License

MIT License — Copyright (c) 2026 Muhammad Naza Firmansyah. See [LICENSE](LICENSE).
