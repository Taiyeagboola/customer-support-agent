# Customer Support Agent

This project is a graph-based workflow customer support agent built using **Agent Development Kit (ADK) 2.0**. It operates as a customer support representative for a shipping company.

## Workflow Overview

The system uses a graph structure (`google.adk.workflow.Workflow`) to orchestrate execution:

```mermaid
graph TD
    START --> classifier[Classifier Node]
    classifier -->|shipping| shipping_faq[Shipping FAQ Agent]
    classifier -->|unrelated| decline[Decline Node]
```

1. **Classifier Node (`classifier`)**: Analyzes the incoming user query. It uses a hybrid approach (keyword check followed by Gemini AI fallback) to classify the query as either `shipping` (related to tracking, rates, delivery, returns) or `unrelated`.
2. **Shipping FAQ Agent (`shipping_faq`)**: If classified as shipping, control routes to this agent. It uses Gemini to answer the shipping question based on the company's FAQ knowledge.
3. **Decline Node (`decline`)**: If classified as unrelated, control routes to this custom node, which politely explains that it only handles shipping inquiries.

## Project Structure

```
customer-support-agent/
├── app/
│   ├── __init__.py
│   ├── agent.py               # Core graph, agents, and nodes logic
│   ├── fast_api_app.py        # FastAPI server interface
│   └── app_utils/
│       ├── telemetry.py       # Telemetry configuration
│       └── typing.py          # Custom typing / Feedback models
├── tests/
│   ├── unit/
│   │   └── test_dummy.py
│   └── integration/
│       └── test_agent.py      # Integration test for the workflow
├── scratch_run.py             # Script to run queries locally in memory
└── pyproject.toml             # Project dependency declaration
```

## Setup and Running

1. Install dependencies:
   ```bash
   uv pip install -e .
   ```
2. Configure API Key:
   ```bash
   # On Windows (PowerShell)
   $env:GEMINI_API_KEY="your-api-key"
   # On Linux/macOS
   export GEMINI_API_KEY="your-api-key"
   ```
3. Test locally in memory:
   ```bash
   python scratch_run.py
   ```
4. Run integration tests:
   ```bash
   pytest tests/
   ```
