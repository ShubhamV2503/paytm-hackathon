# Paytm Merchant Mix Experiment Engine

> **Hackathon Problem Statement:** *"Payments: Win Acceptance and Engagement"*  
> **Team:** **bonz.ai** — Shubham Vishwakarma, Jeet Nakrani, Vembu Konar  
> **Data Notice:** All merchant profiles, transactions, and experiment results are **100% SYNTHETIC**. No real Paytm accounts, payment rails, or customer PII are connected.

An AI-powered merchant payment intelligence, scenario simulation, and controlled experimentation platform built around the closed-loop workflow:

**`IDENTIFY → SIMULATE → EXPERIMENT → MEASURE → LEARN`**

---

## Core Modules Implemented

1. **Overview & Judge Demo Mode** — One-click **"Run Demo Experiment"** executing the entire workflow deterministically (`seed=20261215`) plus **"Reset Demo Data"**.
2. **Merchant Intelligence Dashboard (Module A)** — 10 unit-economics KPIs, 6 Recharts visualizations (payment mix, daily volume, success vs failed, conversion by method, AOV by method, net contribution by method), 5 interactive filters, failure reasons, segment breakdown, and explainable ML diagnostics.
3. **AI Opportunity Detection (Module B)** — Dynamically computes statistically grounded opportunities from the underlying synthetic dataset and `scikit-learn` conversion models (`LogisticRegression` + `HistGradientBoostingClassifier`).
4. **AI Scenario Simulator (Module C)** — Compares Scenario A (Baseline), Scenario B, and Scenario C with transparent step-by-step formulas, margin dilution alerts, and strict GMV ≠ Net Contribution accounting.
5. **Experiment Manager (Module D)** — Create, start (interim monitoring), and complete controlled experiments with deterministic SHA-256 randomization, configurable random seed, and compliance guardrails.
6. **Experiment Impact Dashboard (Module E)** — Two-proportion Z-test, Wald & Bootstrap 95% confidence intervals, incremental net contribution, guardrail checks, and strict causal vs. inconclusive executive summaries.
7. **AI Business Copilot (Module F)** — Conversational assistant grounded in live backend metrics via an LLM provider abstraction (`local-deterministic-engine` by default — zero paid API keys required; optional Gemini API support).
8. **Multi-Merchant Profiles (Module G)** — Switch seamlessly between **Apex Electronics Mumbai**, **Verve Apparel & Lifestyle**, and **FreshBasket Daily Grocery** (12,900 total synthetic attempts).

---

## Project Structure

```text
Paytm_Hackathon/
├── backend/
│   ├── api/            # FastAPI REST endpoints
│   ├── data/           # SQLite repository & deterministic synthetic data generator
│   ├── experiments/    # Seeded randomization, z-test, bootstrap CIs & guardrails
│   ├── models/         # Pydantic v2 request/response schemas
│   ├── services/       # Analytics, ML engine, Opportunity Engine, Copilot, Demo
│   ├── simulation/     # Transparent Scenario A/B/C unit-economics simulator
│   ├── config.py       # Environment configuration
│   └── main.py         # FastAPI app entrypoint
├── frontend/           # React + TypeScript + Vite + Tailwind CSS + Recharts
├── scripts/
│   └── generate_data.py
├── tests/              # Pytest unit & API integration tests
├── docs/
│   ├── ARCHITECTURE.md
│   └── DATA_DICTIONARY.md
├── .env.example
├── requirements.txt
└── README.md
```

---

## Quick Setup & Run Instructions

### Prerequisites
- Python 3.11+ (tested on Python 3.13)
- Node.js 20+ & npm

### 1. Environment Configuration (Optional)
Copy `.env.example` to `.env` if you want to customize settings (works out-of-the-box without an `.env` file or API keys):

**Windows (PowerShell):**
```powershell
Copy-Item .env.example .env
```
**macOS / Linux:**
```bash
cp .env.example .env
```

### 2. Backend Setup & Run

**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe scripts/generate_data.py --force
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload --port 8000
```

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python scripts/generate_data.py --force
uvicorn backend.main:app --reload --port 8000
```

Backend API runs at `http://127.0.0.1:8000` (Swagger docs at `http://127.0.0.1:8000/docs`).

### 3. Frontend Setup & Run (in a second terminal)

**Windows / macOS / Linux:**
```bash
cd frontend
npm install
npm run dev
```

Open **`http://localhost:5173`** in your browser.

---

## Demo Credentials & Judge Demo Mode

- **One-Click Entry:** Click **"Enter Judge Demo Mode (No Config Required)"** on the login screen.
- **Pre-filled Analyst Login:** `analyst@bonz-demo.local` / `PaytmMix@2026`
- **One-Click Full Loop:** Click **"Run Demo Experiment"** in the Overview or top header to run `Identify → Simulate → Experiment → Measure → Learn` end-to-end with seed `20261215`.

---

## Running Automated Tests

**Windows (PowerShell):**
```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

**macOS / Linux:**
```bash
pytest -v
```
