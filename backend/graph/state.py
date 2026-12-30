from typing import Any, TypedDict


class TestState(TypedDict):
    run_id: str
    frontend_url: str
    backend_url: str

    requirements: str
    openapi_spec: dict[str, Any]
    scenarios: list[dict[str, Any]]

    test_cases: list[dict[str, Any]]
    smoke_tests: list[dict[str, Any]]
    regression_tests: list[dict[str, Any]]

    auth_token: str | None
    resource_ids: dict[str, Any]

    api_results: list[dict[str, Any]]
    ui_results: list[dict[str, Any]]

    execution_logs: list[dict[str, Any]]
    failed_tests: list[dict[str, Any]]
    final_report: str
