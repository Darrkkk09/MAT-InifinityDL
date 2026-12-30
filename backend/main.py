import json
import uuid
from pathlib import Path
from urllib.parse import urlparse

from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from graph.workflow import build_workflow
from parsers import parse_openapi, parse_requirements, parse_scenarios


app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

INPUT_FOLDER = Path("input")
OUTPUT_FOLDER = Path("output")
RUN_META = {}


# Used to check that a URL starts with http or https
def validate_url(url: str):
    parsed_url = urlparse(url)

    if parsed_url.scheme not in ["http", "https"] :
        raise HTTPException(
            status_code=400,
            detail=f"Invalid URL: {url}"
        )


@app.get("/")
def home():
    return {
        "message": "Backend is running"
    }


@app.post("/upload-inputs")
async def upload_inputs(
    requirements_file: UploadFile = File(...),
    openapi_file: UploadFile = File(...),
    scenarios_file: UploadFile = File(...),
    frontend_url: str = Form(...),
    backend_url: str = Form(...)
):
    validate_url(frontend_url)
    validate_url(backend_url)

    run_id = str(uuid.uuid4())
    run_folder = INPUT_FOLDER / run_id
    run_folder.mkdir(parents=True, exist_ok=True)

    files = {
        "requirements.md": requirements_file,
        "openapi.json": openapi_file,
        "scenarios.json": scenarios_file
    }

    for filename, uploaded_file in files.items():
        content = await uploaded_file.read()

        if not content:
            raise HTTPException(
                status_code=400,
                detail=f"{filename} is empty"
            )

        if filename.endswith(".json"):
            try:
                json.loads(content)
            except (json.JSONDecodeError, UnicodeDecodeError):
                raise HTTPException(
                    status_code=400,
                    detail=f"{filename} contains invalid JSON"
                )

        file_path = run_folder / filename
        file_path.write_bytes(content)

    RUN_META[run_id] = {
        "frontend_url": frontend_url,
        "backend_url": backend_url
    }

    return {
        "message": "Inputs uploaded successfully",
        "run_id": run_id,
        "frontend_url": frontend_url,
        "backend_url": backend_url,
        "status": "ready"
    }


@app.post("/run-tests/{run_id}")
async def run_tests(run_id: str):
    run_folder = INPUT_FOLDER / run_id
    if not run_folder.exists() or run_id not in RUN_META:
        raise HTTPException(status_code=404, detail="Run ID not found")

    requirements = parse_requirements(run_folder / "requirements.md")
    openapi_spec = parse_openapi(run_folder / "openapi.json")
    scenarios = parse_scenarios(run_folder / "scenarios.json")

    initial_state = {
        "run_id": run_id,
        "frontend_url": RUN_META[run_id]["frontend_url"],
        "backend_url": RUN_META[run_id]["backend_url"],
        "requirements": requirements,
        "openapi_spec": openapi_spec,
        "scenarios": scenarios,
        "test_cases": [],
        "smoke_tests": [],
        "regression_tests": [],
        "auth_token": None,
        "resource_ids": {},
        "api_results": [],
        "ui_results": [],
        "execution_logs": [],
        "failed_tests": [],
        "final_report": ""
    }

    workflow = build_workflow()
    final_state = await workflow.ainvoke(initial_state)

    return {
        "run_id": run_id,
        "status": "completed",
        "total_tests": len(final_state["api_results"]) + len(final_state["ui_results"]),
        "failed_count": len(final_state["failed_tests"]),
        "report": final_state["final_report"]
    }


@app.get("/results/{run_id}")
def get_results(run_id: str):
    output_folder = OUTPUT_FOLDER / run_id
    report_path = output_folder / "report.md"
    log_path = output_folder / "execution_log.json"

    if not report_path.exists():
        raise HTTPException(status_code=404, detail="Results not found")

    return {
        "run_id": run_id,
        "report": report_path.read_text(encoding="utf-8"),
        "logs": json.loads(log_path.read_text(encoding="utf-8"))
    }
