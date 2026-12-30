from tools.api_executor import execute_api_test


# Used to run all API tests and save shared tokens and resource IDs
async def api_agent_node(state):
    base_url = state["backend_url"]
    openapi_spec = state["openapi_spec"]
    api_tests = [test for test in state["test_cases"] if test["agent"].lower() == "api"]

    auth_token = state.get("auth_token")
    resource_ids = dict(state.get("resource_ids", {}))
    api_results = []
    logs = list(state.get("execution_logs", []))

    for test in api_tests:
        result = await execute_api_test(
            base_url=base_url,
            test_case=test,
            openapi_spec=openapi_spec,
            auth_token=auth_token
        )

        if result["extracted_token"]:
            auth_token = result["extracted_token"]

        if result["extracted_id"] is not None:
            resource_ids["id"] = result["extracted_id"]
            resource_ids[test["id"]] = result["extracted_id"]

        api_results.append(result)
        logs.append({
            "agent": "api",
            "test_id": result["test_id"],
            "passed": result["passed"],
            "attempts": result["attempts"],
            "error": result["error"]
        })

    return {
        "auth_token": auth_token,
        "resource_ids": resource_ids,
        "api_results": api_results,
        "execution_logs": logs
    }
