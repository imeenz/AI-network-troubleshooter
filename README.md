# AI Network Troubleshooter

An AI-assisted network troubleshooting platform that investigates connectivity incidents, runs controlled diagnostics, correlates collected evidence, and produces an explainable root-cause analysis with practical recommendations.

The project combines a React dashboard, a FastAPI service, a tool-driven investigation agent, and a PostgreSQL database. Diagnostic actions are selected from an explicit registry; the agent is restricted by validation rules and does not run arbitrary shell commands.

## Table of Contents

- [Overview](#overview)
- [Technology Stack](#technology-stack)
- [Features](#features)
- [Architecture](#architecture)
- [How It Works](#how-it-works)
- [Diagnostic Tools](#diagnostic-tools)
- [Requirements](#requirements)
- [Installation](#installation)
- [Configuration](#configuration)
- [Running the Application](#running-the-application)
- [API Reference](#api-reference)
- [Testing and Evaluation](#testing-and-evaluation)
- [Security](#security)
- [Limitations](#limitations)

## Overview

Network issues can involve several layers: interface state, routing, gateway reachability, DNS resolution, transport ports, and application availability. Checking each layer manually can be time-consuming.

AI Network Troubleshooter accepts a problem description, selects relevant diagnostic tools, collects their results as evidence, and uses that evidence to build a diagnosis. The dashboard also supports running individual diagnostics directly.

The investigation output includes:
- Actions selected and executed by the agent
- Structured diagnostic evidence
- A final diagnosis and recommendations
- Root-cause hypotheses with supporting and contradicting evidence
- Confidence information produced by the RCA layer

## Technology Stack

| Area | Technologies |
|---|---|
| Backend API | Python, FastAPI, Uvicorn |
| AI investigation | OpenAI API, asynchronous client |
| Agent logic | Python, tool registry, decision validation |
| Root-cause analysis | Evidence mapping, hypothesis generation and scoring |
| Network diagnostics | ping, traceroute, ip, Nmap, curl, DNS lookup |
| Database | PostgreSQL 16 |
| ORM and migrations | SQLAlchemy 2, Alembic, asyncpg |
| Frontend | React 19, TypeScript 6, Vite 8 |
| Styling and icons | Tailwind CSS 4, Lucide React |
| Testing | pytest, pytest-asyncio, HTTPX |
| Local services | Docker Compose |

## Features

### AI-assisted investigation

Describe an incident in natural language and let the agent choose the next relevant diagnostic action. The investigation is bounded by a configurable maximum iteration count.

### Evidence-based root-cause analysis

The RCA layer generates candidate hypotheses, maps collected evidence to them, scores them, and builds a diagnosis report. The report distinguishes evidence-backed findings from uncertainty.

### Individual diagnostics

Run a diagnostic tool directly from the dashboard and inspect structured results, execution duration, errors, and raw command output where available.

### Human-controlled remediation requests

The API supports remediation proposals for the allowlisted actions `dns_lookup` and `flush_dns_cache`. Requests require an API key and must be explicitly approved before execution. The AI investigation agent itself does not perform remediation.

### Dashboard

The React interface provides an overview of diagnostic capabilities, direct diagnostic execution, and an AI investigation panel with the resulting diagnosis and RCA information.

## Architecture

```text
AI-network-troubleshooter/
├── agent/                     # Investigation agent and reasoning components
│   ├── remediation/           # Approval and remediation handling
│   ├── loop.py                # Investigation loop
│   ├── llm_planner.py          # LLM-based action planning
│   ├── validator.py            # Decision and target validation
│   ├── evidence_mapper.py      # Evidence-to-hypothesis mapping
│   ├── hypotheses.py           # Root-cause hypothesis generation
│   └── rca_engine.py           # Hypothesis scoring and RCA
├── apps/
│   ├── api/
│   │   └── app/
│   │       ├── db/             # Async database session
│   │       ├── routes/         # Diagnostics, investigations, remediation
│   │       ├── main.py         # FastAPI application
│   │       └── models.py       # SQLAlchemy models
│   └── web/                    # React + TypeScript dashboard
├── database/
│   └── migrations/             # Alembic migrations
├── docs/
│   └── screenshots/            # Dashboard and diagnostic screenshots
├── evaluation/                 # RCA evaluation scripts
├── tests/                      # API tests
├── tools/
│   ├── common/                 # Shared diagnostic result abstractions
│   ├── network/                # Network diagnostic implementations
│   └── registry.py             # Approved diagnostic tool registry
├── .env.example
├── alembic.ini
└── docker-compose.yml
```

### Main components

- **Frontend:** sends diagnostic and investigation requests to the API through the Vite `/api` development proxy.
- **FastAPI:** exposes diagnostic, investigation, health-check, and remediation endpoints.
- **Agent:** asks the LLM to choose among registered tools, validates the decision, executes the selected tool, and stores the resulting evidence in the investigation state.
- **Diagnostic registry:** exposes only explicitly registered network tools.
- **RCA layer:** maps evidence to hypotheses and builds a structured root-cause report.
- **PostgreSQL:** stores incident and remediation-request records.

## How It Works

### 1. Incident input

A user describes the network problem in the dashboard. The investigation API accepts an incident description (up to 2,000 characters) and a maximum iteration count.

### 2. Tool selection

The LLM planner receives the incident, previously collected evidence, and the available tool descriptions. It returns one structured decision: either a tool to execute or a diagnosis.

### 3. Decision validation

Before execution, the validator checks that:
- The requested action is a registered tool.
- Required arguments are present and correctly structured.
- Diagnostic targets are grounded in the incident or previous evidence, except for the explicitly permitted connectivity probe targets.
- An identical tool action is not repeated.

### 4. Diagnostic execution

The agent executor invokes the selected tool through the registry. Each tool returns a structured result containing success or failure information, diagnostic data, evidence, and execution duration.

### 5. Evidence analysis

The investigation loop adds the result to its state and continues until a diagnosis is produced or the iteration limit is reached. The RCA service then evaluates hypotheses against the collected evidence.

### 6. Diagnosis and recommendations

The API returns the investigation status, actions, evidence, diagnosis, recommendations, and RCA report. The dashboard presents the result for review.

### 7. Optional remediation workflow

Remediation is a separate, API-key-protected workflow. A request is proposed, approved or rejected by an authorized caller, and can only then be executed. Approval is not performed automatically by the investigation agent.

## Diagnostic Tools

The current registry exposes the following tools:

| Tool | Purpose |
|---|---|
| `ping` | Tests host reachability and extracts packet loss and latency statistics |
| `dns_lookup` | Checks DNS resolution for a supplied hostname |
| `traceroute` | Traces the network path and parses hop information |
| `interfaces` | Lists network interfaces, operational state, and IP addresses |
| `routes` | Reads the routing table and identifies default routes |
| `port_check` | Checks specified TCP ports using Nmap |
| `http_check` | Checks HTTP/HTTPS availability and response information using curl |

## Screenshots

### Dashboard and diagnostics

![Diagnostic dashboard](docs/screenshots/diagnostic.png)

### Ping

![Ping diagnostic](docs/screenshots/ping_diagnostic.png)

### DNS lookup

![DNS diagnostic](docs/screenshots/dns_diagnostic.png)

### Traceroute

![Traceroute diagnostic](docs/screenshots/traceroute_diagnostic.png)

### Network interfaces and routes

![Network interfaces](docs/screenshots/interfaces.png)

![Routing table](docs/screenshots/routes.png)

### Port and HTTP checks

![Port check](docs/screenshots/port_check.png)

![HTTP check](docs/screenshots/http_check.png)

## Requirements

### Software

- Linux environment (the diagnostic tools invoke Linux networking commands)
- Python 3.11 or newer
- Node.js and npm (compatible with the Vite version in `apps/web/package.json`)
- PostgreSQL 16, or Docker with Docker Compose
- Git

### Network utilities

Install the command-line tools used by the diagnostic modules:
- `iproute2` for interface and route inspection
- `iputils-ping` for ICMP checks
- `traceroute` for path tracing
- `nmap` for TCP port checks
- `curl` for HTTP checks
- A DNS lookup utility required by the DNS diagnostic implementation

The application runs these tools as subprocesses. Ensure they are installed and available on the API process' `PATH`.

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/imeenz/AI-network-troubleshooter.git
cd AI-network-troubleshooter
```

### 2. Create the environment file

```bash
cp .env.example .env
```

Edit `.env` and set secure values. Add your OpenAI API key as described in [Configuration](#configuration).

### 3. Start PostgreSQL

The included Compose file defines PostgreSQL 16 and n8n. To start only the database:

```bash
docker compose up -d postgres
```

The Compose database defaults are for local development. Change the credentials before using the setup outside a private development environment.

### 4. Install backend dependencies

From the repository root:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r apps/api/requirements.txt
```

### 5. Apply database migrations

From the repository root, with the virtual environment activated and `.env` configured:

```bash
PYTHONPATH=apps/api:. alembic upgrade head
```

## Configuration

The root `.env.example` contains the database and remediation settings:

| Variable | Purpose |
|---|---|
| `POSTGRES_DB` | PostgreSQL database name used by the Compose service |
| `POSTGRES_USER` | PostgreSQL user used by the Compose service |
| `POSTGRES_PASSWORD` | PostgreSQL password used by the Compose service |
| `DATABASE_URL` | SQLAlchemy asynchronous PostgreSQL connection string |
| `REMEDIATION_API_KEY` | Secret required to access remediation endpoints |

The AI investigation client also requires:

| Variable | Purpose |
|---|---|
| `OPENAI_API_KEY` | API key used by the OpenAI client |

Add `OPENAI_API_KEY` to your local `.env` file. Do not commit real credentials or share them in screenshots or logs.

Example local database URL:

```env
DATABASE_URL=postgresql+asyncpg://troubleshooter:change_me@localhost:5432/network_troubleshooter
OPENAI_API_KEY=your_openai_api_key
REMEDIATION_API_KEY=replace-with-a-long-random-secret
```

Use credentials consistent with your PostgreSQL configuration. The values in this example are placeholders, not production secrets.

## Running the Application

Run each component from the repository root in a separate terminal.

### 1. Start the backend API

Activate the virtual environment, then run:

```bash
PYTHONPATH=apps/api:. uvicorn app.main:app --app-dir apps/api --reload
```

The API is available at:

- API base: `http://127.0.0.1:8000`
- Interactive Swagger documentation: `http://127.0.0.1:8000/docs`
- Health check: `http://127.0.0.1:8000/health`
- Database health check: `http://127.0.0.1:8000/health/db`

### 2. Start the frontend

In another terminal:

```bash
cd apps/web
npm install
npm run dev
```

Open the Vite URL printed in the terminal (normally `http://localhost:5173`). The Vite development server proxies `/api` requests to the backend at `http://127.0.0.1:8000`.

### 3. Stop local services

To stop the Compose services:

```bash
docker compose down
```

To remove the local database and n8n data volumes as well (destructive):

```bash
docker compose down -v
```

## API Reference

The FastAPI application provides interactive endpoint documentation at `/docs`.

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/health` | API health status |
| `GET` | `/health/db` | Checks PostgreSQL connectivity |
| `GET` | `/diagnostics/tools` | Lists registered diagnostic tools |
| `POST` | `/diagnostics/{tool_name}` | Executes a registered diagnostic |
| `POST` | `/investigations` | Runs an AI-assisted investigation |
| `POST` | `/remediation/proposals` | Creates a remediation proposal |
| `GET` | `/remediation/proposals/{request_id}` | Retrieves a proposal |
| `POST` | `/remediation/proposals/{request_id}/approve` | Approves a pending proposal |
| `POST` | `/remediation/proposals/{request_id}/reject` | Rejects a pending proposal |
| `POST` | `/remediation/proposals/{request_id}/execute` | Executes an approved, allowlisted action |

All `/remediation` endpoints require the `X-API-Key` request header.

### Example: start an investigation

```bash
curl -X POST http://127.0.0.1:8000/investigations \
  -H "Content-Type: application/json" \
  -d '{
    "incident": "I cannot reach 1.1.1.1 from this machine.",
    "max_iterations": 3
  }'
```

### Example: list available diagnostic tools

```bash
curl http://127.0.0.1:8000/diagnostics/tools
```

## Testing and Evaluation

The repository contains tests for the agent, decision validation, diagnostic tools, evidence mapping, RCA, remediation handling, and API routes.

Run the unit and integration tests from the repository root:

```bash
python -m pytest
```

The API test fixture requires a dedicated test database URL. Configure `TEST_DATABASE_URL` to point to a disposable PostgreSQL test database before running the API tests. The fixture creates and drops its test tables, so do not point it at a database containing data you need to keep.

Example:

```bash
export TEST_DATABASE_URL="postgresql+asyncpg://USER:PASSWORD@localhost:5432/network_troubleshooter_test"
python -m pytest
```

The project also includes RCA evaluation scripts:

```bash
python evaluation/rca_benchmark.py
python evaluation/rca_edge_benchmark.py
```

These scripts evaluate diagnosis behavior against defined scenarios. Their output is evaluation evidence, not a substitute for testing against every real network environment.

Frontend checks:

```bash
cd apps/web
npm run lint
npm run build
```

Record test totals and benchmark scores from the actual run when publishing results; they are intentionally not hard-coded here.

## Security

- The agent is instructed to use only explicitly available diagnostic tools and never execute arbitrary shell commands.
- Tool decisions are validated against the registry before execution.
- Diagnostic targets must be grounded in the incident or collected evidence, with only explicitly permitted probe targets exempted.
- Repeated identical actions are rejected.
- Diagnostic commands are invoked with argument lists rather than shell-interpolated command strings.
- Remediation endpoints are protected by an API key checked with constant-time comparison.
- Remediation actions are allowlisted and require an explicit approval state before execution.
- Do not expose `.env`, API keys, database passwords, or test credentials.
- Run the service with least privilege and restrict access to diagnostic endpoints; some network utilities may reveal internal network information.

## Limitations

- Diagnostic results depend on the host operating system, installed command-line utilities, network permissions, DNS configuration, and firewall behavior.
- ICMP, traceroute probes, port scans, and HTTP checks may be blocked or filtered by remote networks.
- The agent can only reason from the evidence returned by its registered tools. Missing or contradictory evidence can limit the confidence of a diagnosis.
- The LLM-based investigation requires a valid OpenAI API key and may incur API usage costs.
- The maximum iteration count bounds the number of agent investigation cycles; it does not guarantee that every issue can be isolated.
- The remediation workflow currently supports only its explicitly allowlisted DNS actions. It is not a general-purpose system repair or command execution facility.
- The included Docker Compose configuration is intended for local development, not production deployment.

---

**Note:** This project is intended as a network troubleshooting and learning platform. Review diagnostic targets and remediation proposals before running them in environments you do not own or administer.
