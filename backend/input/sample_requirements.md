# Application Requirements

- **REQ-01 (P0 - Smoke):** The backend server must respond with `200 OK` on `GET /` and return a JSON message confirming the backend is running.
- **REQ-02 (P0 - Smoke):** The frontend home page must load and display the heading "Multi-Agent Testing Framework".
- **REQ-03 (P1 - Regression):** The backend must return `404` when requesting results for an unknown `run_id` via `GET /results/{run_id}`.
- **REQ-04 (P1 - Regression):** The frontend must show an error message if the user clicks "Run Tests" without selecting all three input files.
