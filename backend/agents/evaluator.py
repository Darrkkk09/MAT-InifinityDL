import json
from pathlib import Path

from dotenv import load_dotenv
from langchain_core.prompts import ChatPromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI


load_dotenv()

llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash")

rca_prompt = ChatPromptTemplate.from_messages([
    ("system", """
    You are a QA evaluator.
    Given a list of failed tests and their errors,
    write a short Root Cause Analysis (RCA) for each failed test.
    Keep it clear and simple.
    """),
    ("human", """
    Failed tests:
    {failed_tests}
    """)
])


# Used to evaluate results, run RCA, and save execution_log.json and report.md
def evaluator_node(state):
    run_id = state["run_id"]
    all_results = state.get("api_results", []) + state.get("ui_results", [])
    failed_tests = [result for result in all_results if not result["passed"]]

    total = len(all_results)
    passed_count = total - len(failed_tests)

    rca_text = "All tests passed. No failures to analyze."
    if failed_tests:
        chain = rca_prompt | llm
        response = chain.invoke({"failed_tests": json.dumps(failed_tests, indent=2)})
        if isinstance(response.content, list):
            rca_text = "\n".join(
                block.get("text", "") if isinstance(block, dict) else str(block)
                for block in response.content
            )
        else:
            rca_text = str(response.content)

    lines = [
        "# Test Execution Report",
        "",
        f"- **Run ID:** {run_id}",
        f"- **Total Tests:** {total}",
        f"- **Passed:** {passed_count}",
        f"- **Failed:** {len(failed_tests)}",
        "",
        "## Test Results by Requirement",
        ""
    ]

    for result in all_results:
        status = "PASS" if result["passed"] else "FAIL"
        error_note = f" - {result['error']}" if result.get("error") else ""
        lines.append(f"- `{result.get('req_id')}` | `{result.get('test_id')}`: **{status}**{error_note}")

    lines.extend([
        "",
        "## Root Cause Analysis",
        "",
        rca_text
    ])

    report_text = "\n".join(lines)

    output_dir = Path("output") / run_id
    output_dir.mkdir(parents=True, exist_ok=True)

    log_path = output_dir / "execution_log.json"
    log_path.write_text(json.dumps(state.get("execution_logs", []), indent=2), encoding="utf-8")

    report_path = output_dir / "report.md"
    report_path.write_text(report_text, encoding="utf-8")

    return {
        "failed_tests": failed_tests,
        "final_report": report_text
    }
