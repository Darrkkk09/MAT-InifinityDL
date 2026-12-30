from jsonschema import validate, ValidationError


# Used to resolve simple local $ref pointers in an OpenAPI schema
def resolve_ref(schema: dict, openapi_spec: dict) -> dict:
    if "$ref" not in schema:
        return schema

    ref_parts = schema["$ref"].lstrip("#/").split("/")
    current = openapi_spec

    for part in ref_parts:
        current = current.get(part, {})

    return current


# Used to get the expected JSON schema for an endpoint response
def get_response_schema(openapi_spec: dict, path: str, method: str, status_code: int) -> dict | None:
    paths = openapi_spec.get("paths", {})
    operation = paths.get(path, {}).get(method.lower(), {})
    responses = operation.get("responses", {})
    response_info = responses.get(str(status_code), {})

    content = response_info.get("content", {})
    json_content = content.get("application/json", {})
    schema = json_content.get("schema")

    if not schema:
        return None

    return resolve_ref(schema, openapi_spec)


# Used to validate an API response body against its OpenAPI schema
def validate_response_schema(openapi_spec: dict, path: str, method: str, status_code: int, body) -> tuple[bool, str | None]:
    schema = get_response_schema(openapi_spec, path, method, status_code)

    if not schema:
        return True, None

    try:
        full_schema = dict(schema)
        if "components" in openapi_spec:
            full_schema["components"] = openapi_spec["components"]
        validate(instance=body, schema=full_schema)
        return True, None
    except ValidationError as error:
        return False, error.message
