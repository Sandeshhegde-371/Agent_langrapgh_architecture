# 🤖 AI Agent Framework

A modular, production-ready microservice for AI-powered test automation. Built with FastAPI, LangGraph, Ollama, and Pydantic.

---

## ✨ Features

- **Plug-and-Play Prompts** — System prompts stored as external `.txt` files, loaded at runtime with TTL caching
- **Extensible Agent System** — Add new agents by creating a prompt file + class, zero core changes
- **Full Pipeline** — Requirement → TestCase → BDD → Automation via LangGraph
- **Individual Agent APIs** — Each agent callable independently via REST
- **Internal Tools** — RepoAgent scans project repos for framework-aware automation
- **Async-First** — Fully async with concurrent request support
- **Structured Logging** — JSON logs with per-request tracing via request IDs

---

## 🏗️ Architecture

```
app/
├── api/                  # FastAPI route handlers (thin layer)
│   ├── routes_agents.py  # Individual agent endpoints
│   └── routes_pipeline.py# Pipeline endpoint
├── agents/               # AI agent implementations
│   ├── base_agent.py     # Abstract base class
│   ├── requirement_agent.py
│   ├── testcase_agent.py
│   ├── bdd_agent.py
│   ├── automation_agent.py
│   └── insights_agent.py
├── graphs/               # LangGraph workflows
│   └── pipeline_graph.py # Full pipeline state graph
├── services/             # Business logic / orchestration
│   ├── agent_service.py  # Individual agent orchestration
│   └── pipeline_service.py
├── tools/                # Internal tools (not exposed via API)
│   └── repo_agent.py     # Filesystem scanner / framework detector
├── schemas/              # Pydantic input/output models
│   ├── common.py         # AgentResponse wrapper
│   ├── requirement.py
│   ├── testcase.py
│   ├── bdd.py
│   ├── automation.py
│   ├── insights.py
│   └── pipeline.py
├── core/                 # Infrastructure
│   ├── config.py         # Settings via pydantic-settings
│   ├── prompt_loader.py  # Prompt loading with TTL cache
│   ├── ollama_client.py  # Async Ollama wrapper with retries
│   └── logging.py        # Structured logging + request ID middleware
├── prompts/              # 📝 External prompt files (edit these!)
│   ├── requirement_agent.txt
│   ├── testcase_agent.txt
│   ├── bdd_agent.txt
│   ├── automation_agent.txt
│   └── insights_agent.txt
└── main.py               # FastAPI app factory
```

---

## 🚀 Quick Start

### Prerequisites

- **Python 3.11+**
- **Ollama** installed and running ([ollama.ai](https://ollama.ai))
- A model pulled: `ollama pull llama3`

### Setup

```bash
# 1. Create virtual environment
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Linux/Mac

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure (edit .env)
# Update OLLAMA_MODEL if using a different model

# 4. Start the server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Verify

```bash
# Health check
curl http://localhost:8000/health

# Open API docs
# Browser: http://localhost:8000/docs
```

---

## 📡 API Endpoints

| Method | Endpoint              | Description                          |
|--------|-----------------------|--------------------------------------|
| GET    | `/health`             | Health check (app + Ollama status)   |
| POST   | `/agent/requirement`  | Extract requirements from story      |
| POST   | `/agent/testcase`     | Generate test cases from requirements|
| POST   | `/agent/bdd`          | Convert test cases to BDD scenarios  |
| POST   | `/agent/automation`   | Generate automation scripts          |
| POST   | `/agent/insights`     | Analyze content for quality insights |
| POST   | `/pipeline/full`      | Run full pipeline (all 4 stages)     |

### Example: Requirement Agent

```bash
curl -X POST http://localhost:8000/agent/requirement \
  -H "Content-Type: application/json" \
  -d '{
    "story": "As a user, I want to login with email and password so that I can access my dashboard.",
    "context": "Web application using React + FastAPI"
  }'
```

### Example: Full Pipeline

```bash
curl -X POST http://localhost:8000/pipeline/full \
  -H "Content-Type: application/json" \
  -d '{
    "story": "As a user, I want to login with email and password so that I can access my dashboard.",
    "context": "Web application using React + FastAPI",
    "language": "python",
    "target_framework": "playwright"
  }'
```

---

## 🔌 Adding a New Agent

**3 steps — zero core changes:**

### 1. Create the prompt file

```
app/prompts/my_new_agent.txt
```

Write the system prompt with clear instructions for the LLM (role, input format, output JSON structure).

### 2. Create the agent class

```python
# app/agents/my_new_agent.py
from app.schemas.my_new import MyNewInput, MyNewOutput
from .base_agent import BaseAgent

class MyNewAgent(BaseAgent[MyNewInput, MyNewOutput]):
    agent_name = "my_new_agent"  # matches prompt filename

    def format_input(self, input_data: MyNewInput) -> str:
        return f"Analyze: {input_data.content}"

    def parse_output(self, raw_response: str) -> MyNewOutput:
        data = self._try_parse_json(raw_response)
        return MyNewOutput(**data)
```

### 3. Add the API route

```python
# In app/api/routes_agents.py
@router.post("/my-new-agent")
async def run_my_new_agent(input_data: MyNewInput, request: Request):
    # Follow the existing pattern
    ...
```

---

## 🔧 Configuration

All settings are in `.env`:

| Variable           | Default                    | Description                    |
|--------------------|----------------------------|--------------------------------|
| `OLLAMA_BASE_URL`  | `http://localhost:11434`   | Ollama server URL              |
| `OLLAMA_MODEL`     | `llama3`                   | LLM model name                 |
| `OLLAMA_TIMEOUT`   | `120`                      | Request timeout (seconds)      |
| `PROMPT_CACHE_TTL` | `300`                      | Prompt cache lifetime (seconds)|
| `LOG_LEVEL`        | `INFO`                     | Minimum log level              |
| `LOG_FORMAT`       | `json`                     | Log format: `json` or `console`|

---

## 📝 Prompt Engineering

Prompts live in `app/prompts/` as `.txt` files. Each prompt should:

1. **Define the agent's role** clearly
2. **Specify the input format** the agent will receive
3. **Define the exact JSON output structure** expected
4. **Include rules** for consistent, high-quality output

The `PromptLoader` caches prompts with a configurable TTL. To update a prompt:
- Edit the `.txt` file
- Wait for cache expiry (default 300s), OR
- Restart the server

---

## 📄 License

MIT
