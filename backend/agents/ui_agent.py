from tools.browser_executor import execute_ui_test


# Used to run all UI tests using shared runtime data from the API agent
async def ui_agent_node(state):
    frontend_url = state["frontend_url"]
    run_id = state["run_id"]
    ui_tests = [test for test in state["test_cases"] if test["agent"].lower() == "ui"]

    shared_data = dict(state.get("resource_ids", {}))
    if state.get("auth_token"):
        shared_data["auth_token"] = state["auth_token"]

    ui_results = []
    logs = list(state.get("execution_logs", []))

    for test in ui_tests:
        result = await execute_ui_test(
            frontend_url=frontend_url,
            test_case=test,
            run_id=run_id,
            shared_data=shared_data
        )

        ui_results.append(result)
        logs.append({
            "agent": "ui",
            "test_id": result["test_id"],
            "passed": result["passed"],
            "recoveries": result["recoveries"],
            "screenshot": result["screenshot"],
            "error": result["error"]
        })

    return {
        "ui_results": ui_results,
        "execution_logs": logs
    }
