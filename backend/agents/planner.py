import json
from typing import Any, List, Optional

from dotenv import load_dotenv
from langchain_core.prompts import ChatPromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel


load_dotenv()


class UIStep(BaseModel):
    action: str
    selector: Optional[str] = None
    fallback_selectors: List[str] = []
    value: str = ""


class TestCase(BaseModel):
    id: str
    req_id: str
    name: str
    priority: str
    test_type: str
    agent: str
    description: str
    method: Optional[str] = None
    endpoint: Optional[str] = None
    expected_status: Optional[int] = None
    payload: Optional[dict[str, Any]] = None
    steps: List[UIStep] = []


class TestPlan(BaseModel):
    tests: List[TestCase]


llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash")
planner_llm = llm.with_structured_output(TestPlan)

prompt = ChatPromptTemplate.from_messages([
    ("system", """
    You are a test planner.
    Generate test cases from the given requirements,
    OpenAPI specification and user scenarios.

    Identify P0 critical paths.
    Set test_type to "smoke" for P0 tests and "regression" for other tests.
    Assign each test's agent to either "api" or "ui".

    For API tests, fill method, endpoint, expected_status and optional payload.
    For UI tests, fill steps using actions: goto, fill, click, expect_text.
    Use {{auth_token}} or {{id}} when a UI step needs data from an API test.
    """),
    ("human", """
    Requirements:
    {requirements}

    OpenAPI:
    {openapi}

    Scenarios:
    {scenarios}
    """)
])


# Used to plan smoke and regression tests from the uploaded inputs
def planner_node(state):
    chain = prompt | planner_llm
    last_error = None

    for attempt in range(1, 4):
        try:
            plan = chain.invoke({
                "requirements": state["requirements"],
                "openapi": json.dumps(state["openapi_spec"]),
                "scenarios": json.dumps(state["scenarios"])
            })
            break
        except Exception as error:
            last_error = error
    else:
        raise last_error

    all_tests = [test.model_dump() for test in plan.tests]
    smoke_tests = [test for test in all_tests if test["test_type"].lower() == "smoke"]
    regression_tests = [test for test in all_tests if test["test_type"].lower() != "smoke"]

    return {
        "test_cases": all_tests,
        "smoke_tests": smoke_tests,
        "regression_tests": regression_tests
    }
