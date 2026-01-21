# Inference Scan Assistant

Standalone service for social media scan analytics and "Scan Assistant" functionality.

## Features
- Intention routing for scan queries.
- Scan Dashboard API integration.
- LLM response generation (Gemini, GPT-4, etc.).

## Setup
1. Copy `.env.example` to `secrets/.env-dev` (or appropriate profile).
2. Install dependencies: `pip install .` or use poetry/uv.
3. Run: `uvicorn src.scan_assistant.main:app --reload`

## Environment Variables
- `PROFILE_ACTIVE`: dev, test, prod
- `SCAN_DASHBOARD_API`: URL to Scan Dashboard
- `OPENAI_API_KEY`: API Key
- `GEMINI_API_KEY`: API Key (mapped in gateway)
