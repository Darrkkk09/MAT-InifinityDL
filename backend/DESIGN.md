# Architecture & Design (`DESIGN.md`)

## 1. Overview

This project is an autonomous multi-agent testing framework built with **FastAPI**, **LangGraph**, **LangChain (Gemini)**, **HTTPX**, **JSON Schema**, and **Playwright**.

It accepts `requirements.md`, `openapi.json`, `scenarios.json`, a target frontend URL, and a target backend URL. It then plans tests, runs API and UI checks, shares runtime values across layers, handles failures gracefully, and generates a summary report with Root Cause Analysis (RCA).

---

## 2. Execution Workflow

```text
POST /upload-inputs
        │
        ▼
POST /run-tests/{run_id}
        │
        ▼
START → planner → api_agent → ui_agent → evaluator → END
                                              │
                                              ▼
                               output/<run_id>/execution_log.json
                               output/<run_id>/report.md
                               output/<run_id>/screenshots/*.png
```

1. FastAPI validates and saves the 3 input files under `input/<run_id>/`.
2. `parsers.py` reads the files into Python objects.
3. FastAPI creates the initial `TestState` and runs the LangGraph workflow (`workflow.ainvoke`).
4. Each agent runs in order and updates the shared state.
5. `evaluator.py` saves the final report and execution logs to `output/<run_id>/`.

---

## 3. Agent Responsibilities

| Agent | File | Responsibility |
|---|---|---|
| **Planner** | `agents/planner.py` | Reads `requirements.md`, `openapi.json`, and `scenarios.json`. Uses Gemini to generate test cases, label P0 critical paths as `smoke` and others as `regression`, and assign each test to `api` or `ui`. |
| **API Specialist** | `agents/api_agent.py` | Runs all API tests using `tools/api_executor.py` (HTTPX). Validates status codes and OpenAPI JSON response schemas (`tools/schema_validator.py`). Extracts `auth_token` and resource `id` values into shared state. |
| **UI Specialist** | `agents/ui_agent.py` | Runs all UI tests using `tools/browser_executor.py` (Playwright Chromium). Reuses `auth_token` and `resource_ids` from the API agent, replaces `{{variable}}` placeholders, recovers from changed selectors using fallback locators, and captures screenshots on failure. |
| **Evaluator / Reporter** | `agents/evaluator.py` | Combines API and UI results, identifies failed tests, maps results back to `req_id`, asks Gemini for a short Root Cause Analysis (RCA) on failures, and writes `execution_log.json` and `report.md`. |

---

## 4. Shared State Management

All agents communicate through a single LangGraph `TypedDict` called `TestState` (`graph/state.py`):

- **Run info:** `run_id`, `frontend_url`, `backend_url`
- **Inputs:** `requirements`, `openapi_spec`, `scenarios`
- **Planned tests:** `test_cases`, `smoke_tests`, `regression_tests`
- **Cross-layer runtime state:** `auth_token`, `resource_ids`
- **Execution results:** `api_results`, `ui_results`, `execution_logs`
- **Evaluation:** `failed_tests`, `final_report`

Because every agent reads from and writes to `TestState`, there is no need for a database or complex message passing.

---

## 5. Inter-Agent Communication

- Agents never call each other directly.
- LangGraph controls the execution order (`planner` → `api_agent` → `ui_agent` → `evaluator`).
- Cross-layer handoff happens through `TestState`:
  - `planner` writes `test_cases`, `smoke_tests`, and `regression_tests`.
  - `api_agent` writes `auth_token` and `resource_ids`.
  - `ui_agent` reads `auth_token` and `resource_ids` and injects them into UI steps using `{{auth_token}}` or `{{id}}`.
  - `evaluator` reads `api_results`, `ui_results`, and `execution_logs`.

---

## 6. Error Recovery Strategies

1. **Network / API Retries (`tools/retry_handler.py`):**
   - `retry_async` retries temporary network errors and `5xx` server responses up to 3 times with a 1-second delay.
   - The number of attempts is recorded in `execution_log.json`.

2. **Malformed LLM Output Recovery (`agents/planner.py`):**
   - Gemini output is validated against Pydantic models (`TestPlan` / `TestCase`).
   - If parsing or validation fails, the planner retries up to 3 times.

3. **UI Selector Fallback (`tools/browser_executor.py`):**
   - `find_locator` tries the primary selector first.
   - If it is not visible within 3 seconds, it tries each selector in `fallback_selectors`.
   - Any successful fallback is recorded in `recoveries`.

4. **Strict Pass/Fail & Failure Artifacts:**
   - A test is never marked as passed unless all checks actually succeed (status code + JSON schema for API; all browser steps for UI).
   - Failed UI tests automatically save a PNG screenshot to `output/<run_id>/screenshots/<test_id>.png`.

---

## 7. Output Artifacts

Each run creates its own folder under `output/<run_id>/`:

- `execution_log.json` — structured execution trace with retries, recoveries, screenshots, and errors.
- `report.md` — summary of passed/failed tests mapped to requirement IDs (`req_id`) plus automated Root Cause Analysis.
- `screenshots/*.png` — browser screenshots captured when UI tests fail.
