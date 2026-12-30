import httpx

from tools.retry_handler import retry_async
from tools.schema_validator import validate_response_schema


# Used to send a single API request and return the result
async def execute_api_test(
    base_url: str,
    test_case: dict,
    openapi_spec: dict,
    auth_token: str | None = None
) -> dict:
    method = test_case.get("method", "GET").upper()
    path = test_case.get("endpoint", "/")
    expected_status = test_case.get("expected_status", 200)
    payload = test_case.get("payload")
    url = base_url.rstrip("/") + path

    headers = {}
    if auth_token:
        headers["Authorization"] = f"Bearer {auth_token}"

    async def send_request():
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.request(method, url, json=payload, headers=headers)
            if response.status_code >= 500:
                raise RuntimeError(f"Server error: {response.status_code}")
            return response

    try:
        response, attempts = await retry_async(send_request)
    except Exception as error:
        return {
            "test_id": test_case.get("id"),
            "req_id": test_case.get("req_id"),
            "passed": False,
            "attempts": 3,
            "error": str(error),
            "status_code": None,
            "extracted_token": None,
            "extracted_id": None
        }

    try:
        body = response.json()
    except Exception:
        body = response.text

    status_ok = response.status_code == expected_status
    schema_ok, schema_error = validate_response_schema(
        openapi_spec, path, method, response.status_code, body
    )

    extracted_token = None
    extracted_id = None
    if isinstance(body, dict):
        extracted_token = body.get("access_token") or body.get("token")
        extracted_id = body.get("id")

    passed = status_ok and schema_ok
    error_message = None
    if not status_ok:
        error_message = f"Expected status {expected_status}, got {response.status_code}"
    elif not schema_ok:
        error_message = f"Schema mismatch: {schema_error}"

    return {
        "test_id": test_case.get("id"),
        "req_id": test_case.get("req_id"),
        "passed": passed,
        "attempts": attempts,
        "status_code": response.status_code,
        "error": error_message,
        "extracted_token": extracted_token,
        "extracted_id": extracted_id
    }
