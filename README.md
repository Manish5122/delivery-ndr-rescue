# Dellivery NDR Rescue
### AI-Powered Delivery Failure Recovery & Customer Engagement Platform

An intelligent delivery recovery platform designed to reduce Return-to-Origin (RTO) losses by identifying Non-Delivery Reports (NDRs), engaging customers, and coordinating delivery recovery workflows.

---

## Overview

Failed delivery attempts create operational costs, customer dissatisfaction, and increased RTO rates for logistics companies and e-commerce businesses.

**Dellivery NDR Rescue** aims to address this problem through AI-assisted customer communication, shipment monitoring, and recovery orchestration.

The platform provides an operations dashboard to monitor NDR shipments, manage customer conversations, track recovery activities, and support human intervention when required.

## Key Features

### 1. NDR Shipment Management
- Monitor failed delivery shipments.
- Search and inspect shipment records.
- Track delivery failure reasons and shipment status.
- View shipment recovery information.

### 2. AI-Assisted Customer Engagement
- Multilingual customer communication workflows.
- AI-assisted conversation initiation.
- Customer response processing.
- Delivery recovery assistance.

### 3. Conversation Management
- Manage customer conversations linked to shipment AWB numbers.
- Maintain conversation message history.
- Track conversation status.
- Support human takeover workflows.

### 4. Operations Dashboard
- Total NDR shipments.
- Customer engagement metrics.
- Resolved shipment tracking.
- RTO monitoring.
- Delivery recovery performance indicators.

### 5. Safety & Audit
- PII masking utilities.
- Customer opt-out handling.
- Human intervention support.
- Shipment activity timelines.
- Idempotency protection for supported actions.

---

## Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | React, JavaScript, Vite |
| Backend | Python, FastAPI |
| API | REST APIs |
| AI / Agent | Python-based Rescue Agent |
| HTTP Client | HTTPX |
| Data | JSONL pilot shipment dataset |
| Deployment | Docker, Docker Compose |
| Development | Git, GitHub, VS Code |

---

## Architecture

```text
                 Operations Dashboard
                    React + Vite
                         |
                         | REST API
                         |
                  FastAPI Backend
                         |
          +--------------+--------------+
          |              |              |
     Shipment        Rescue Agent    Safety &
     Management      & Conversations  Audit
          |              |              |
          +--------------+--------------+
                         |
                    TMS Client
                         |
              Transportation System
```

---

## Project Structure

```text
delivery-ndr-rescue/
│
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── agent.py
│   │   ├── config.py
│   │   ├── schemas.py
│   │   ├── security.py
│   │   └── tms.py
│   │
│   ├── tests/
│   ├── requirements.txt
│   ├── .env.example
│   └── Dockerfile
│
├── frontend/
│   ├── src/
│   │   ├── main.jsx
│   │   └── style.css
│   ├── package.json
│   └── index.html
│
├── docs/
├── pilot_pack/
├── Dockerfile
├── docker-compose.yml
├── .gitignore
└── README.md
```

---

## Getting Started

### Prerequisites

Install the following:

- Python 3.10 or later
- Node.js and npm
- Git
- Docker Desktop (optional)

### 1. Clone the Repository

```bash
git clone https://github.com/Manish5122/delivery-ndr-rescue.git

cd delivery-ndr-rescue
```

### 2. Backend Setup

Open a terminal:

```bash
cd backend

python -m venv venv
```

Activate the environment on Windows Git Bash:

```bash
source venv/Scripts/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Configure environment variables using the example file:

```bash
cp .env.example .env
```

Update `.env` with the required configuration.

Start the backend:

```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Backend:

`http://127.0.0.1:8000`

API documentation:

`http://127.0.0.1:8000/docs`

### 3. Frontend Setup

Open another terminal:

```bash
cd frontend

npm install
```

Create the frontend environment file:

```env
VITE_API_URL=http://127.0.0.1:8000
```

Start the frontend:

```bash
npm run dev
```

Frontend:

`http://localhost:5173`

---

## API Overview

The backend exposes REST endpoints for health monitoring, shipment operations, conversations, and evaluation workflows.

| Endpoint | Method | Purpose |
|---|---|---|
| `/health` | GET | Backend health check |
| `/api/ops/shipments` | GET | Retrieve operational shipment records |
| `/api/ops/metrics` | GET | Retrieve dashboard metrics |
| `/api/ops/conversations` | GET | Retrieve conversations |
| `/api/eval/conversations` | POST | Start an evaluation conversation |
| `/api/ops/conversations/{id}` | GET | Retrieve conversation details |
| `/api/ops/conversations/{id}/takeover` | POST | Initiate human takeover |

See the interactive Swagger documentation at `/docs` for request and response schemas.

---

## Security Considerations

- Environment variables are used for configuration.
- Secret files should never be committed to version control.
- PII masking utilities support safer handling of customer information.
- Customer opt-out handling is included in the recovery workflow.
- Human intervention supports escalation of customer interactions.

**Note:** The current implementation uses in-memory operational state and pilot data. Production deployment would require persistent storage, authentication and authorization, stronger audit infrastructure, and production-grade monitoring.

---

## Future Improvements

- Persistent database integration.
- Advanced shipment filtering and analytics.
- Real-time event processing.
- More robust AI intent classification.
- Additional Indian language support.
- Automated retry and recovery recommendations.
- Role-based access control.
- Production-grade observability and monitoring.
- Scalable deployment infrastructure.

---

## Project Goal

Build an AI-powered delivery recovery system that helps logistics operations reduce avoidable RTOs, improve customer communication, and make delivery recovery workflows more efficient.

---

## Author

**Manish5122**

GitHub: https://github.com/Manish5122

---

*Dellivery NDR Rescue — Give every failed delivery another chance.*