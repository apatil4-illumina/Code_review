# Code Review Agent

Production-oriented, multi-language code review agent built with **FastAPI**, **LangGraph**, and a **hybrid deterministic + multi-role LLM pipeline** — following the same architecture pattern as the Illumina AI Hackathon project.

Supports review of **Python**, **SQL**, **dbt**, and **Snowflake** code.

## Architecture (Hackathon Pattern)

```
Deterministic pre-checks (free, fast)
  → Cross-file semantic review
  → Build lineage graph
  → RAG retrieval (Chroma DB — org standards)
  → LLM Call 1: Generate findings (reviewer role)
  → LLM Call 2: Validate findings (adversarial self-correction)
  → Return structured findings + confidence scores
```

### LLM Providers (pluggable via .env)

| Provider | Env value | Notes |
|----------|-----------|-------|
| Azure OpenAI | `azure_openai` | Illumina enterprise default |
| OpenAI | `openai` | Direct API |
| AWS Bedrock | `bedrock` | Claude Sonnet via AWS (hackathon pattern) |
| Anthropic | `anthropic` | Claude direct API |
| Google Gemini | `gemini` | Google Cloud |

### Two LLM Roles (like the hackathon)

| Role | Purpose | Temperature |
|------|---------|-------------|
| **review** | Generate initial findings | 0.1 |
| **validate** | Adversarial self-correction — remove false positives, add confidence | 0.0 |

### RAG (Chroma DB)

Org standards from `config/org_standards.yaml` are indexed into Chroma DB.
At review time, only the **most relevant** standards are retrieved and injected into the prompt.

## Project Structure

```
code-review-agent/
├── backend/
│   ├── app.py
│   ├── config.py
│   ├── config/org_standards.yaml
│   ├── graph/          # LangGraph workflow
│   ├── models/         # Pydantic schemas
│   └── services/
│       ├── llm.py      # Multi-role LLM (review + validate)
│       ├── rag.py      # Chroma RAG for org standards
│       ├── detector.py
│       ├── static_checks.py
│       ├── lineage.py
│       └── cross_file.py
└── README.md
```

## Setup

### 1. Install dependencies

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. Configure `.env`

```powershell
copy .env.example .env
```

Pick your provider and fill in credentials. Example for **AWS Bedrock** (hackathon pattern):

```env
LLM_PROVIDER=bedrock
AWS_ACCESS_KEY_ID=...
AWS_SECRET_ACCESS_KEY=...
AWS_REGION=us-east-1
BEDROCK_MODEL_ID=anthropic.claude-sonnet-4-20250514-v1:0
```

Example for **Azure OpenAI** (Illumina enterprise):

```env
LLM_PROVIDER=azure_openai
AZURE_OPENAI_API_KEY=...
AZURE_OPENAI_ENDPOINT=https://<resource>.openai.azure.com/
AZURE_OPENAI_DEPLOYMENT_NAME=gpt-4o
```

### 3. Run

```powershell
uvicorn app:app --reload
```

API docs: http://localhost:8000/docs

## Example Response

```json
{
  "findings": [
    {
      "file": "models/stg_orders.sql",
      "line": 3,
      "severity": "warning",
      "message": "SELECT * may cause performance issues",
      "suggested_fix": "List specific columns",
      "category": "performance",
      "confidence": 0.92
    }
  ],
  "report": "One performance concern found...",
  "validation": {
    "total_generated": 3,
    "total_validated": 1,
    "removed_as_false_positive": 2,
    "overall_confidence": 0.92,
    "validator_notes": "Removed 2 style-only findings that were not actionable"
  }
}
```

## Next Steps

- GitHub PR trigger ("Run agent review" button)
- Postgres findings history
- Slack weekly digest
- Next.js frontend
