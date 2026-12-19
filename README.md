# AI Research Agent

An AI-powered research assistant that searches the web, extracts
relevant information, and generates structured research reports
grounded in collected source evidence.

## Features

- Agentic research workflow
- Tavily-powered web search and extraction
- Groq and Ollama LLM support
- Evidence-grounded report generation
- Source tracking and extraction statistics
- FastAPI backend
- Streamlit frontend
- API key authentication
- Request rate limiting
- URL validation and extraction safeguards
- Docker Compose deployment

## Architecture

- Frontend: Streamlit
- Backend: FastAPI
- Agent: Python
- LLM integration: OpenAI-compatible client
- Web search and extraction: Tavily
- Testing: pytest
- Deployment: Docker Compose

## Project Structure

```text
AI_Research_Agent/
├── agent/
├── api/
│   └── routes/
├── config/
├── frontend/
│   ├── components/
│   ├── utils/
│   └── .streamlit/
├── tools/
├── tests/
├── Dockerfile.api
├── Dockerfile.frontend
├── compose.yaml
├── requirements.txt
├── requirements-dev.txt
├── .env.example
└── README.md