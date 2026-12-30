import json
from pathlib import Path


# Used to parse the requirements.md file
def parse_requirements(file_path: Path) -> str:
    if not file_path.exists():
        raise FileNotFoundError(f"Requirements file not found: {file_path}")

    return file_path.read_text(encoding="utf-8")


# Used to parse the openapi.json file
def parse_openapi(file_path: Path) -> dict:
    if not file_path.exists():
        raise FileNotFoundError(f"OpenAPI file not found: {file_path}")

    content = file_path.read_text(encoding="utf-8")
    data = json.loads(content)

    if not isinstance(data, dict) or "paths" not in data:
        raise ValueError("openapi.json must be an object containing a 'paths' key")

    return data


# Used to parse the scenarios.json file
def parse_scenarios(file_path: Path) -> list:
    if not file_path.exists():
        raise FileNotFoundError(f"Scenarios file not found: {file_path}")

    content = file_path.read_text(encoding="utf-8")
    data = json.loads(content)

    if isinstance(data, list):
        return data

    if isinstance(data, dict) and isinstance(data.get("scenarios"), list):
        return data["scenarios"]

    raise ValueError("scenarios.json must be a list or an object with a 'scenarios' list")
